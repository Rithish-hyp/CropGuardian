"""
Firebase to Arduino Bridge Script
Run this on the laptop connected to Arduino

This script:
1. Listens to Firebase for animal_detected changes
2. Sends '1' or '0' to Arduino via Serial COM7
"""

import serial
import time
import firebase_admin
from firebase_admin import credentials, db

# --- CONFIGURATION ---
ARDUINO_PORT = "COM7"  # Change if needed
BAUD_RATE = 9600
FIREBASE_URL = "https://smartcropprotection-3bd4c-default-rtdb.firebaseio.com/"

# --- Initialize Firebase ---
print("🔄 Connecting to Firebase...")
try:
    if not firebase_admin._apps:
        cred = credentials.Certificate("serviceAccountKey.json")
        firebase_admin.initialize_app(cred, {'databaseURL': FIREBASE_URL})
    print("✅ Firebase connected!")
except Exception as e:
    print(f"❌ Firebase error: {e}")
    print("💡 Make sure serviceAccountKey.json is in the same folder")
    exit(1)

# --- Initialize Arduino ---
print(f"🔄 Connecting to Arduino on {ARDUINO_PORT}...")
try:
    arduino = serial.Serial(ARDUINO_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)  # Wait for Arduino reset
    print(f"✅ Arduino connected on {ARDUINO_PORT}!")
except Exception as e:
    print(f"❌ Arduino error: {e}")
    print(f"💡 Check if Arduino is connected on {ARDUINO_PORT}")
    exit(1)

# --- Firebase Reference ---
iot_ref = db.reference('/decision/iot')

# --- Track last state to avoid spamming ---
last_state = None

print("\n" + "="*50)
print("🚀 BRIDGE RUNNING - Listening for camera detections...")
print("="*50 + "\n")

# --- Main Loop ---
try:
    while True:
        try:
            # Read current state from Firebase
            data = iot_ref.get()
            
            if data:
                camera_detected = data.get('animal_detected', False)
                animal_type = data.get('animal_type', 'unknown')
                distance = data.get('distance_cm', '--')
                
                # Only send if state changed
                if camera_detected != last_state:
                    command = '1' if camera_detected else '0'
                    arduino.write(command.encode())
                    
                    if camera_detected:
                        print(f"🚨 ALERT! Camera detected: {animal_type}")
                        print(f"   → Sent '1' to Arduino (ACTIVATE)")
                    else:
                        print(f"✅ All clear - Sent '0' to Arduino (DEACTIVATE)")
                    
                    last_state = camera_detected
                
                # Read distance from Arduino
                if arduino.in_waiting > 0:
                    try:
                        line = arduino.readline().decode().strip()
                        if line.isdigit():
                            print(f"📏 Ultrasonic distance: {line} cm")
                    except:
                        pass
            
            time.sleep(0.5)  # Poll every 500ms
            
        except Exception as e:
            print(f"⚠️ Error: {e}")
            time.sleep(1)

except KeyboardInterrupt:
    print("\n\n🛑 Bridge stopped by user")
    arduino.close()
