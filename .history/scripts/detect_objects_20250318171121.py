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

# Configure logging to log security events
LOG_FILE = "logs/security.log"
logging.basicConfig(filename=LOG_FILE, level=logging.INFO,
                    format="%(asctime)s - %(message)s", datefmt="%Y-%m-%d %H:%M:%S")

# Log system startup
logging.info("🔴 Smart Surveillance System Started.")
print("[INFO] Smart Surveillance System Started.")

# Load YOLO model
print("[INFO] Loading YOLO model...")
model = YOLO("models/best.pt")  # Ensure your trained model is here

# Function to exit the system
def exit_system():
    global cap, root
    print("[INFO] Exiting Smart Surveillance System...")
    logging.info("🛑 Smart Surveillance System Exited Successfully.")
    
    cap.release()
    cv2.destroyAllWindows()
    root.quit()  # Close the GUI window
    root.destroy()
    print("[INFO] Surveillance system shut down successfully.")
    logging.info("✅ Surveillance system shut down successfully.")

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
def record_audio(audio_filename, duration=5, sample_rate=44100):
    print(f"[INFO] Recording Audio: {audio_filename}")
    logging.info(f"🎙️ Recording audio: {audio_filename}")
    
    audio_data = sd.rec(int(sample_rate * duration), samplerate=sample_rate, channels=2, dtype='int16')
    sd.wait()
    write(audio_filename, sample_rate, audio_data)

    print(f"[INFO] Audio saved: {audio_filename}")
    logging.info(f"✅ Audio saved: {audio_filename}")

# Video Recording Function
def record_video(video_filename, record_duration=10):
    print(f"[INFO] Recording Video: {video_filename}")
    logging.info(f"📹 Recording video: {video_filename}")

    cap = cv2.VideoCapture(0)
    fourcc = cv2.VideoWriter_fourcc(*"XVID")
    out = cv2.VideoWriter(video_filename, fourcc, 10.0, (int(cap.get(3)), int(cap.get(4))))

    start_time = time.time()
    while time.time() - start_time < record_duration:
        ret, frame = cap.read()
        if not ret:
            break
        out.write(frame)

    cap.release()
    out.release()

    print(f"[INFO] Video saved: {video_filename}")
    logging.info(f"✅ Video saved: {video_filename}")

# Function to show a message box when an object is detected
def show_alert(threat_type):
    messagebox.showwarning("Security Alert", f"⚠️ {threat_type} detected! Security Alert Issued!")

# Logging Function
def log_detection(threat_type, timestamp):
    message = f"⚠️ Threat detected: {threat_type} at {timestamp}"
    print("[LOG] " + message)  # Print for debugging
    logging.info(message)  # Write to log file

# Start real-time object detection
print("[INFO] Starting object detection...")
cap = cv2.VideoCapture(0)  # Use 1 if the default camera doesn't work

# GUI for Exit Button
root = tk.Tk()
root.title("Smart Surveillance System")
root.geometry("300x100")

exit_button = tk.Button(root, text="Exit System", command=exit_system, font=("Arial", 12), bg="red", fg="white")
exit_button.pack(pady=20)

def run_surveillance():
    global cap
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
                if confidence > 0.1:  # Reduce from 0.3 to 0.1 to capture more objects
                    cv2.rectangle(frame, (int(box.xyxy[0][0]), int(box.xyxy[0][1])),
                                  (int(box.xyxy[0][2]), int(box.xyxy[0][3])),
                                  (0, 0, 255), 2)
                    cv2.putText(frame, f"{label} {confidence:.2f}",
                                (int(box.xyxy[0][0]), int(box.xyxy[0][1]) - 10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)

                    # If a listed object is detected, trigger recording & alert
                    if label in ["pistol", "smartphone", "knife", "monedero", "billete", "tarjeta"]:
                        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                        video_filename = f"events/recorded_videos/{timestamp}_{label}.avi"
                        audio_filename = f"events/recorded_audio/{timestamp}_{label}.wav"

                        # Log the event
                        log_detection(label, timestamp)

                        # Start recording video & audio immediately
                        threading.Thread(target=record_video, args=(video_filename,)).start()
                        threading.Thread(target=record_audio, args=(audio_filename,)).start()

                        # Show alert message box
                        threading.Thread(target=show_alert, args=(label,)).start()

                        # Send alert immediately
                        threading.Thread(target=send_alert, args=(label, timestamp)).start()

        cv2.imshow("Smart Surveillance", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            exit_system()

# Run surveillance in a separate thread
surveillance_thread = threading.Thread(target=run_surveillance)
surveillance_thread.start()

# Run the Tkinter GUI
root.mainloop()
