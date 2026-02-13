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
os.makedirs("logs", exist_ok=True)  # Ensure logs directory exists

# Configure logging
LOG_FILE = "logs/security.log"
logging.basicConfig(filename=LOG_FILE, level=logging.INFO,
                    format="%(asctime)s - %(message)s", datefmt="%Y-%m-%d %H:%M:%S")

# Log system startup
logging.info("🔴 Smart Surveillance System Started.")
print("[INFO] Smart Surveillance System Started.")

# Check if OpenCV can display windows (useful for headless servers)
HAS_DISPLAY = os.environ.get("DISPLAY") is not None
print(f"[INFO] OpenCV display available: {HAS_DISPLAY}")

# Load YOLO model
print("[INFO] Loading YOLO model...")
model = YOLO("models/best.pt")  # Ensure your trained model is here

# Security alert function (email notifications)
def send_alert(threat_type, timestamp):
    try:
        msg = EmailMessage()
        msg.set_content(f"🚨 Security Alert! A {threat_type} has been detected at {timestamp}!")

        msg["Subject"] = f"🔴 Security Alert: {threat_type} Detected"
        msg["From"] = "your-email@example.com"
        msg["To"] = "security-team@example.com"

        with smtplib.SMTP("smtp.example.com", 587) as server:
            server.starttls()
            server.login("your-email@example.com", "your-password")
            server.send_message(msg)

        print(f"[ALERT] Security alert sent for {threat_type}!")
        logging.info(f"📩 Email alert sent for {threat_type} at {timestamp}")

    except Exception as e:
        print(f"[ERROR] Failed to send email alert: {e}")
        logging.error(f"[ERROR] Email sending failed: {e}")

# Audio Recording Function
def record_audio():
    """Continuously records audio in chunks."""
    while True:
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        audio_filename = f"events/recorded_audio/{timestamp}.wav"
        
        try:
            device_info = sd.query_devices(kind='input')
            channels = min(device_info['max_input_channels'], 2)  # Use available channels (1 or 2)
            print(f"[INFO] Using audio input with {channels} channel(s).")

            audio_data = sd.rec(int(44100 * 60), samplerate=44100, channels=channels, dtype='int16')
            sd.wait()
            write(audio_filename, 44100, audio_data)

            print(f"[INFO] Audio saved: {audio_filename}")
            logging.info(f"✅ Audio recorded: {audio_filename}")
        except Exception as e:
            print(f"[ERROR] Audio recording failed: {e}")
            logging.error(f"[ERROR] Audio recording failed: {e}")
            break  # Stop if audio fails

# Video Recording Function
def record_video():
    """Continuously records video in 5-minute segments."""
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("[ERROR] Video capture failed. Ensure your camera is connected.")
        logging.error("[ERROR] Video capture failed. No camera detected.")
        return

    fourcc = cv2.VideoWriter_fourcc(*"XVID")

    while True:
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        video_filename = f"events/recorded_videos/{timestamp}.avi"
        out = cv2.VideoWriter(video_filename, fourcc, 10.0, (int(cap.get(3)), int(cap.get(4))))

        start_time = time.time()
        while time.time() - start_time < 300:  # Record for 5 minutes
            ret, frame = cap.read()
            if not ret:
                break
            out.write(frame)

            if HAS_DISPLAY:  # Display only if GUI is available
                cv2.imshow("Smart Surveillance", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):  
                cap.release()
                out.release()
                print("[INFO] Exiting Smart Surveillance System...")
                logging.info("🛑 Smart Surveillance System Exited Successfully.")
                return  # Exit the function

        out.release()

# Start video and audio recording in separate threads
video_thread = threading.Thread(target=record_video, daemon=True)
audio_thread = threading.Thread(target=record_audio, daemon=True)
video_thread.start()
audio_thread.start()

# Start real-time object detection
print("[INFO] Starting object detection...")
cap = cv2.VideoCapture(0)  # Use 1 if the default camera doesn't work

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

                # Reduce threshold for more sensitivity
                if confidence > 0.1:
                    cv2.rectangle(frame, (int(box.xyxy[0][0]), int(box.xyxy[0][1])),
                                  (int(box.xyxy[0][2]), int(box.xyxy[0][3])),
                                  (0, 0, 255), 2)
                    cv2.putText(frame, f"{label} {confidence:.2f}",
                                (int(box.xyxy[0][0]), int(box.xyxy[0][1]) - 10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)

                    # Log all detected objects
                    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                    logging.info(f"⚠️ Detected: {label} at {timestamp}")

        if HAS_DISPLAY:
            cv2.imshow("Smart Surveillance", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):  
            break

except KeyboardInterrupt:
    print("\n[INFO] System interrupted! Exiting safely...")
    logging.info("🛑 Smart Surveillance System Interrupted and Exited.")

finally:
    cap.release()
    cv2.destroyAllWindows()
    print("[INFO] Surveillance system shut down successfully.")
    logging.info("✅ Surveillance system shut down successfully.")
