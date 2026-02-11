from ultralytics import YOLO
import cv2
from datetime import datetime

# Load pre-trained YOLO model
model = YOLO("yolov8n.pt")  # nano version = fast

intruder_map = {
    # Requested mappings
    "pig": "wild_boar",
    "cow": "cow",
    "bird": "parrot",
    "monkey": "monkey",
    
    # Broad/Miss-classification mappings (Fixes for Wild Boar & Monkey)a
    "bear": "wild_boar",
    "sheep": "wild_boar",
    "horse": "wild_boar",
    "dog": "monkey",      # Monkeys often look like dogs to small models
    "cat": "monkey",      # or cats
    "teddy bear": "monkey" # or teddy bears
}

def is_night():
    current_hour = datetime.now().hour
    return current_hour < 6 or current_hour > 18

def take_action(intruder):
    msg = ""
    if intruder == "wild_boar" or is_night():
        msg = "NIGHT ALERT: Wild Boar detected"
        print("🚨 " + msg)
        # Trigger buzzer + LED
    elif intruder == "parrot":
        msg = "Bird deterrent activated"
        print("🔊 " + msg)
    elif intruder == "cow":
        msg = "Farmer alert: Cow detected"
        print("📢 " + msg)
    elif intruder == "monkey":
        msg = "Monkey detected: Activating deterrents"
        print("🐒 " + msg)
    return msg

cap = cv2.VideoCapture(0)

while True:
    ret, frame = cap.read()
    if not ret:
        break

    # Perform inference with lower confidence to catch more
    results = model(frame, conf=0.3)
    
    current_alert = ""

    # Process results
    for r in results:
        boxes = r.boxes
        for box in boxes:
            cls_id = int(box.cls[0])
            label = model.names[cls_id]
            conf = float(box.conf[0])
            
            # Debug: allow user to see what is being detected
            print(f"Detected: {label} ({conf:.2f})")
            
            if label in intruder_map:
                intruder = intruder_map[label]
                current_alert = take_action(intruder)
    
    # Visualize
    annotated_frame = results[0].plot()
    
    # Overlay Alert Text if an alert exists
    if current_alert:
        # Draw red background rectangle for visibility
        cv2.rectangle(annotated_frame, (50, 50), (600, 100), (0, 0, 255), -1)
        # Draw text
        cv2.putText(annotated_frame, current_alert, (60, 90), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    
    cv2.imshow("Crop Intrusion Detection", annotated_frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()