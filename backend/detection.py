import cv2
from ultralytics import YOLO
from datetime import datetime
import time
import threading
import queue

import json
import os
from twilio.rest import Client
import pygame
import firebase_admin
from firebase_admin import credentials, db

class DetectionService:
    def __init__(self):
        self.model = YOLO("yolov8n.pt")
        self.camera = None
        self.is_running = False
        
        # Threading for smooth video
        self.current_frame = None
        self.last_detection_result = None
        self.frame_lock = threading.Lock()
        
        # --- FIREBASE CONFIGURATION ---
        # Initialize Firebase Admin SDK (only once)
        self.firebase_enabled = False
        try:
            if not firebase_admin._apps:
                cred = credentials.Certificate("serviceAccountKey.json")
                firebase_admin.initialize_app(cred, {
                    'databaseURL': 'https://smartcropprotection-3bd4c-default-rtdb.firebaseio.com/'
                })
            
            self.firebase_ref = db.reference('/decision/iot')  # Path matching your database
            self.firebase_enabled = True
            print("✅ Firebase initialized successfully")
        except Exception as e:
            print(f"⚠️ Firebase disabled: {e}")
            print("💡 To enable Firebase, add serviceAccountKey.json to backend folder")
            self.firebase_ref = None
        
        # --- TWILIO SMS CONFIGURATION ---
        # REPLACE THESE WITH YOUR ACTUAL TWILIO CREDENTIALS
        self.TWILIO_SID = "AC_YOUR_TWILIO_SID" 
        self.TWILIO_AUTH_TOKEN = "YOUR_TWILIO_AUTH_TOKEN"
        self.TWILIO_FROM = "+1234567890"  # Your Twilio Number
        self.TWILIO_TO = "+919876543210"    # Farmer's Number
        
        try:
            self.twilio_client = Client(self.TWILIO_SID, self.TWILIO_AUTH_TOKEN)
        except:
            self.twilio_client = None
            print("Twilio init failed - check credentials")

        self.last_sms_time = 0
        self.sms_cooldown = 30  # Seconds between SMS alerts
        
        # Mapping config
        self.intruder_map = {
            "pig": "wild_boar",
            "cow": "cow",
            "bird": "parrot",
            "monkey": "monkey",
            "bear": "wild_boar",
            "sheep": "wild_boar",
            "horse": "wild_boar",
            "dog": "monkey",
            "cat": "monkey",
            "teddy bear": "monkey"
        }
        
        # --- AUDIO DETERRENT CONFIGURATION ---
        pygame.mixer.init()
        self.audio_map = {
            "wild_boar": "audio/fire_crackers.mp3.mp3",
            "parrot": "audio/eagle.mp3.mp3",
            "monkey": "audio/dog_bark.mp3.mp3",
            "cow": "audio/fire_crackers.mp3.mp3"
        }
        self.last_audio_time = 0
        self.audio_cooldown = 5  # Seconds between audio plays
        
        # State
        self.current_status = {
            "is_safe": True,
            "detected_object": None,
            "action_taken": None,
            "alert_msg": None,
            "timestamp": None,
            "image_path": None
        }
        
        # Rate limiting
        self.last_firebase_update = 0
        self.firebase_interval = 2.0  # Seconds
        self.last_arduino_update = 0
        self.arduino_interval = 0.5   # Seconds
        
        self.history_file = "history.json"
        self.detection_history = self.load_history()
        self.start_time = time.time()
        self.last_capture_time = 0

    def load_history(self):
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, 'r') as f:
                    return json.load(f)
            except:
                return []
        return []

    def save_history(self):
        try:
            with open(self.history_file, 'w') as f:
                json.dump(self.detection_history, f)
        except Exception as e:
            print(f"Error saving history: {e}")

    def start_camera(self):
        if self.camera is None:
            self.camera = cv2.VideoCapture(0)
        self.is_running = True

    def stop_camera(self):
        if self.camera:
            self.camera.release()
            self.camera = None
        self.is_running = False
        # Reset status when off
        self.current_status = {
            "is_safe": True,
            "detected_object": None,
            "action_taken": None,
            "alert_msg": None,
            "timestamp": None,
            "image_path": None
        }

    def determine_action(self, intruder):
        msg = ""
        action_type = "None"
        
        if intruder == "wild_boar":
            msg = "NIGHT ALERT: Wild Boar detected"
            action_type = "Buzzer + LED"
        elif intruder == "parrot":
            msg = "Bird deterrent activated"
            action_type = "Sound Wave"
        elif intruder == "cow":
            msg = "Farmer alert: Cow detected"
            action_type = "Farmer Call"
        elif intruder == "monkey":
            msg = "Monkey detected: Activating deterrents"
            action_type = "Ultrasonic"
            
        return msg, action_type

    def send_sms(self, message):
        if not self.twilio_client:
            return
            
        current_time = time.time()
        if (current_time - self.last_sms_time) > self.sms_cooldown:
            try:
                self.twilio_client.messages.create(
                    body=message,
                    from_=self.TWILIO_FROM,
                    to=self.TWILIO_TO
                )
                print(f"SMS Sent: {message}")
                self.last_sms_time = current_time
            except Exception as e:
                print(f"Failed to send SMS: {e}")

    def play_deterrent(self, intruder_type):
        """Play deterrent audio based on intruder type"""
        current_time = time.time()
        if (current_time - self.last_audio_time) > self.audio_cooldown:
            if intruder_type in self.audio_map:
                audio_file = self.audio_map[intruder_type]
                if os.path.exists(audio_file):
                    try:
                        pygame.mixer.music.load(audio_file)
                        pygame.mixer.music.play()
                        print(f"🔊 Playing deterrent: {audio_file}")
                        self.last_audio_time = current_time
                    except Exception as e:
                        print(f"Audio playback error: {e}")
                else:
                    print(f"Audio file not found: {audio_file}")

    def push_to_firebase(self, animal_detected, animal_type=None):
        """Push animal detection status to Firebase Realtime Database"""
        if not self.firebase_enabled:
            return  # Skip if Firebase is not initialized
        
        try:
            update_data = {
                "animal_detected": animal_detected,
                "animal_type": animal_type if animal_type else "unknown",
                "last_seen": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "timestamp": int(time.time())
            }
            self.firebase_ref.update(update_data)
            print(f"📡 Firebase updated: animal_detected = {animal_detected}")
        except Exception as e:
            print(f"Firebase push error: {e}")



    def generate_frames(self):
        frame_count = 0
        last_results = None
        
        while self.is_running and self.camera:
            success, frame = self.camera.read()
            if not success:
                break
            
            frame_count += 1
            
            # Resize frame for faster processing
            small_frame = cv2.resize(frame, (640, 480))
            
            # Run YOLO only every 5th frame to reduce lag
            if frame_count % 5 == 0 or last_results is None:
                results = self.model(small_frame, conf=0.3)
                last_results = results
            else:
                results = last_results
            
            # 2. Process
            detected_label = None
            alert_msg = ""
            action = None
            animal_detected = False  # Default to false
            
            for r in results:
                for box in r.boxes:
                    cls_id = int(box.cls[0])
                    label = self.model.names[cls_id]
                    
                    if label in self.intruder_map:
                        intruder = self.intruder_map[label]
                        detected_label = intruder
                        alert_msg, action = self.determine_action(intruder)
                        animal_detected = True  # Animal detected!
                        
                        # Send SMS if intruder detected
                        if alert_msg:
                            self.send_sms(f"CROP ALERT: {alert_msg}")
                        
                        # Play deterrent audio
                        self.play_deterrent(intruder)
                        
                        # Push to Firebase
                        self.push_to_firebase(animal_detected, intruder)
                        
                        # Update Live Status
                        self.current_status = {
                            "is_safe": False,
                            "detected_object": intruder,
                            "action_taken": action,
                            "alert_msg": alert_msg,
                            "timestamp": datetime.now().isoformat(),
                            "image_path": None # distinct from history item
                        }
                        
                        if frame_count % 30 == 0:
                             print(f"🔴 ALERT: {intruder} detected!")

            if not detected_label:
                # Safe state - No animal detected
                animal_detected = False
                
                # Push to Firebase
                self.push_to_firebase(animal_detected)
                
                if frame_count % 100 == 0:
                     print(f"🟢 Monitoring... (Frame {frame_count})")
                
                self.current_status = {
                    "is_safe": True,
                    "detected_object": None,
                    "action_taken": None,
                    "alert_msg": None,
                    "timestamp": None,
                    "image_path": None
                }

            # 3. Optimize Visualization for Web
            annotated_frame = results[0].plot()
            
            if alert_msg:
                 # Draw red background for alert
                cv2.rectangle(annotated_frame, (50, 50), (600, 100), (0, 0, 255), -1)
                cv2.putText(annotated_frame, alert_msg, (60, 90), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
                
                # Capture Logic: Save IF enough time passed OR it's a new/different detection
                current_time = time.time()
                should_save = False
                
                # Check based on last saved event
                if not self.detection_history:
                    should_save = True
                else:
                    last_event = self.detection_history[-1]
                    # Save if object changed OR 5 seconds cooldown
                    if last_event.get('detected_object') != detected_label or (current_time - self.last_capture_time > 5):
                        should_save = True

                if should_save:
                    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"capture_{timestamp_str}.jpg"
                    filepath = f"captures/{filename}"
                    cv2.imwrite(filepath, annotated_frame)
                    
                    self.last_capture_time = current_time
                    
                    # Create History Record (Decoupled from current_status to include image)
                    history_item = {
                        "is_safe": False,
                        "detected_object": detected_label,
                        "action_taken": action,
                        "alert_msg": alert_msg,
                        "timestamp": datetime.now().isoformat(),
                        "image_path": f"/captures/{filename}"
                    }
                    
                    self.detection_history.append(history_item)
                    self.save_history() # Persist to JSON
            
            # Encode with lower quality (40) for faster streaming
            ret, buffer = cv2.imencode('.jpg', annotated_frame, [cv2.IMWRITE_JPEG_QUALITY, 40])
            frame_bytes = buffer.tobytes()
            
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
