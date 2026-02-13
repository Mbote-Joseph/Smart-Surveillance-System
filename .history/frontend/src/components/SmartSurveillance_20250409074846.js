import React, { useEffect, useState } from "react";
import axios from "axios";

const SmartSurveillance = () => {
  const [logs, setLogs] = useState("");
  const [status, setStatus] = useState("System Active");

  const fetchLogs = async () => {
    try {
      const res = await axios.get("/logs");
      setLogs(res.data);
    } catch (err) {
      setLogs("Could not fetch logs.");
    }
  };

  useEffect(() => {
    fetchLogs();
    const interval = setInterval(fetchLogs, 5000); // refresh every 5 seconds
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="dashboard">
      <header>
        <h1>🔒 Smart Surveillance Dashboard</h1>
        <p className="status">Status: <strong>{status}</strong></p>
      </header>

      <div className="main-content">
        <div className="video-section">
          <h2>Live Camera Feed</h2>
          <img src="/video_feed" alt="Live feed" className="video-stream" />
        </div>

        <div className="log-section">
          <h2>Detection Logs</h2>
          <pre className="log-box">{logs}</pre>
        </div>
      </div>

      <footer>
        <p>&copy; {new Date().getFullYear()} Smart Surveillance System</p>
      </footer>
    </div>
  );
};

export default SmartSurveillance;
