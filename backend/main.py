from fastapi import FastAPI, Response
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from detection import DetectionService
import uvicorn
import os

app = FastAPI()

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all for dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure captures dir exists
os.makedirs("captures", exist_ok=True)
# Mount static files
app.mount("/captures", StaticFiles(directory="captures"), name="captures")

detector = DetectionService()

@app.get("/")
def read_root():
    return {"message": "Crop Protection API is running"}

@app.get("/api/status")
def get_status():
    # If camera is not running, always return safe/idle status
    if not detector.is_running:
        return {
            "system_active": False,
            "detection_status": {
                "is_safe": True,
                "detected_object": None,
                "action_taken": None,
                "alert_msg": None,
                "timestamp": None,
                "image_path": None
            },
            "history_count": len(detector.detection_history)
        }
    
    return {
        "system_active": detector.is_running,
        "detection_status": detector.current_status,
        "history_count": len(detector.detection_history)
    }

@app.get("/api/history")
def get_history():
    return detector.detection_history[-10:] # Return last 10

@app.post("/api/camera/start")
def start_camera():
    detector.start_camera()
    return {"status": "Camera started"}

@app.post("/api/camera/stop")
def stop_camera():
    detector.stop_camera()
    return {"status": "Camera stopped"}

@app.get("/api/video_feed")
def video_feed():
    if not detector.is_running:
         return Response(content="Camera is off", status_code=400)
    return StreamingResponse(detector.generate_frames(), 
                             media_type='multipart/x-mixed-replace; boundary=frame')

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
