import React, { useEffect, useState } from "react";
import axios from "axios";

const Dashboard = () => {
  const [logs, setLogs] = useState("");

  const fetchLogs = async () => {
    try {
      const res = await axios.get("/logs");
      setLogs(res.data);
    } catch (err) {
      setLogs("Unable to fetch logs.");
    }
  };

  useEffect(() => {
    fetchLogs();
    const interval = setInterval(fetchLogs, 5000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="dashboard">
      <div className="top-bar">
        <h1>Smart Surveillance</h1>
        <span>Status: ✅ Active</span>
      </div>
      <div className="content">
        <div className="live-feed">
          <h2>Live Camera Feed</h2>
          <img src="/video_feed" alt="Live stream" />
        </div>
        <div className="log-box">
          <h2>Event Log</h2>
          <pre>{logs}</pre>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
