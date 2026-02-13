from flask import Flask, render_template, Response, jsonify
from flask_cors import CORS
from ultralytics import YOLO
import cv2
import time
import logging
import os
from datetime import datetime

# Paths
LOG_PATH = "../logs/security.log"
MODEL_PATH = "../models/best.pt"

# Create Flask app
app = Flask(__name__)
CORS(app)

# Setup logging
os.makedirs("../logs", exist_ok=True)
logging.basicConfig(filename=LOG_PATH, level=logging.INFO,
                    format="%(asctime)s - %(message)s", datefmt="%Y-%m-%d %H:%M:%S")

# Load model
print("[INFO] Loading YOLOv8 model...")
model = YOLO(MODEL_PATH)

# Initialize webcam
camera = cv2.VideoCapture(0)

# Generate video frames
def gen_frames():
    while True:
        success, frame = camera.read()
        if not success:
            break

        # Run YOLO detection
        results = model(frame, verbose=False)
        for result in results:
            for box in result.boxes:
                confidence = float(box.conf[0])
                class_id = int(box.cls[0])
                label = result.names[class_id]

                if confidence > 0.25:
                    # Draw box
                    (x1, y1, x2, y2) = map(int, box.xyxy[0])
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
                    cv2.putText(frame, f"{label} {confidence:.2f}", (x1, y1 - 10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)

                    # Log detection
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    message = f"⚠️ Detected {label} with confidence {confidence:.2f} at {timestamp}"
                    logging.info(message)
                    print(message)

        # Add timestamp to frame
        cv2.putText(frame, time.strftime('%Y-%m-%d %H:%M:%S'), (10, 25),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

        # Encode to JPEG
        ret, buffer = cv2.imencode('.jpg', frame)
        frame = buffer.tobytes()

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')

@app.route('/')
def index():
    return jsonify({"message": "Smart Surveillance Backend Running"})

@app.route('/video_feed')
def video_feed():
    return Response(gen_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/logs')
def logs():
    try:
        with open(LOG_PATH, 'r') as f:
            log_data = f.read()
        return log_data, 200
    except FileNotFoundError:
        return "No logs found.", 404

# Run the app
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=6000, debug=True)
