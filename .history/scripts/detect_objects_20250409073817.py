import cv2
import datetime
import logging
import threading
import sounddevice as sd
from scipy.io.wavfile import write
from ultralytics import YOLO
import smtplib
from email.message import EmailMessage
import time
import os
import tkinter as tk
from tkinter import messagebox

# Ensure required directories exist
os.makedirs("events/recorded_videos", exist_ok=True)
os.makedirs("events/recorded_audio", exist_ok=True)
os.makedirs("logs", exist_ok=True)

# Configure logging
LOG_FILE = "logs/security.log"
logging.basicConfig(filename=LOG_FILE, level=logging.INFO,
                    format="%(asctime)s - %(message)s", datefmt="%Y-%m-%d %H:%M:%S")

logging.info("🔴 Smart Surveillance System Started.")
print("[INFO] Smart Surveillance System Started.")

HAS_DISPLAY = os.environ.get("DISPLAY") is not None
print(f"[INFO] OpenCV display available: {HAS_DISPLAY}")

# Load YOLO model
print("[INFO] Loading YOLO model...")
model = YOLO("models/best.pt")

# Security alert (optional)
def send_alert(threat_type, timestamp):
    try:
        msg = EmailMessage()
        msg.set_content(f"🚨 Security Alert! A {threat_type} has been detected at {timestamp}!")
        msg["Subject"] = f"🔴 Alert: {threat_type} Detected"
        msg["From"] = "your-email@example.com"
        msg["To"] = "security-team@example.com"

        with smtplib.SMTP("smtp.example.com", 587) as server:
            server.starttls()
            server.login("your-email@example.com", "your-password")
            server.send_message(msg)

        print(f"[ALERT] Alert sent for {threat_type}")
        logging.info(f"📩 Email alert sent for {threat_type} at {timestamp}")
    except Exception as e:
        print(f"[ERROR] Alert failed: {e}")
        logging.error(f"[ERROR] Email failed: {e}")

# Audio Recording
def record_audio():
    while True:
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        audio_filename = f"events/recorded_audio/{timestamp}.wav"
        try:
            devices = sd.query_devices()
            input_dev = sd.default.device[0]
            if input_dev is None or input_dev < 0:
                raise RuntimeError("No valid input device found.")
            channels = min(devices[input_dev]['max_input_channels'], 1)
            print(f"[INFO] Recording audio with {channels} channel(s)...")

            duration = 60  # seconds
            fs = 44100
            audio_data = sd.rec(int(fs * duration), samplerate=fs, channels=channels, dtype='int16')
            sd.wait()
            write(audio_filename, fs, audio_data)
            print(f"[INFO] Audio saved: {audio_filename}")
            logging.info(f"🎙️ Audio recorded: {audio_filename}")
        except Exception as e:
            print(f"[ERROR] Audio error: {e}")
            logging.error(f"[ERROR] Audio recording error: {e}")
            break

# Video Recording
def record_video():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("[ERROR] Cannot access webcam.")
        logging.error("[ERROR] Webcam not found.")
        return

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")  # Use MP4 format

    while True:
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        video_filename = f"events/recorded_videos/{timestamp}.mp4"
        out = cv2.VideoWriter(video_filename, fourcc, 20.0, (width, height))

        print(f"[INFO] Recording video: {video_filename}")
        logging.info(f"📹 Recording video: {video_filename}")

        start_time = time.time()
        while time.time() - start_time < 60:  # Record for 60 seconds
            ret, frame = cap.read()
            if not ret:
                break
            out.write(frame)

            if HAS_DISPLAY:
                cv2.imshow("Smart Surveillance", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                cap.release()
                out.release()
                logging.info("🛑 Exiting by user.")
                return

        out.release()

# Start Recording Threads
video_thread = threading.Thread(target=record_video, daemon=True)
audio_thread = threading.Thread(target=record_audio, daemon=True)
video_thread.start()
audio_thread.start()

# Real-time Object Detection (optional)
print("[INFO] Starting object detection...")
cap = cv2.VideoCapture(0)

try:
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        results = model(frame)

        for result in results:
            for box in result.boxes:
                confidence = box.conf[0]
                label = result.names[int(box.cls[0])]
                print(f"[DEBUG] Detected: {label} with confidence {confidence:.2f}")

                if confidence > 0.25:
                    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                    logging.info(f"⚠️ Detected: {label} at {timestamp}")

                    if HAS_DISPLAY:
                        cv2.rectangle(frame, (int(box.xyxy[0][0]), int(box.xyxy[0][1])),
                                      (int(box.xyxy[0][2]), int(box.xyxy[0][3])),
                                      (0, 0, 255), 2)
                        cv2.putText(frame, f"{label} {confidence:.2f}",
                                    (int(box.xyxy[0][0]), int(box.xyxy[0][1]) - 10),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)

        if HAS_DISPLAY:
            cv2.imshow("Smart Surveillance", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

except KeyboardInterrupt:
    print("\n[INFO] Interrupted. Shutting down.")
    logging.info("🛑 Interrupted by keyboard.")

finally:
    cap.release()
    cv2.destroyAllWindows()
    print("[INFO] Shutdown complete.")
    logging.info("✅ Surveillance system shut down successfully.")
