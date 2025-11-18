import React, { useEffect, useState } from "react";
import { getProfile, logoutUser, uploadFile, indexFile, askNew,getMetrics } from "../services/api";
import { useNavigate } from "react-router-dom";

export default function ProfilePage({ user, setUser }) {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const [conversations, setConversations] = useState([]);
  const [files, setFiles] = useState([]);
  const [selectedFile, setSelectedFile] = useState(null); 
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState(null);
  const [input, setInput] = useState("");
  const [askError, setAskError] = useState(null);

  const [metrics, setMetrics] = useState(null);
  const [metricsError, setMetricsError] = useState(null);

  const navigate = useNavigate();

  useEffect(() => {
    async function fetchData() {
      try {
        setLoading(true);
        const currentUser = await getProfile();
        setUser(currentUser);

        setConversations(currentUser.conversations || []);
        setFiles(currentUser.files || []);
        
        if (currentUser.user_type === "admin") {
          loadMetrics();
        }
        setLoading(false);

      } catch (err) {
        setError(err.message);
        setLoading(false);
      }
    }

    fetchData();
  }, [setUser]);

  const handleLogout = async () => {
    try {
      await logoutUser();
      setUser(null);
      navigate("/login");
    } catch (err) {
      console.error("Logout failed:", err);
      setUser(null); 
      navigate("/login");
    }
  };

  const handleFileChange = (e) => {
    setSelectedFile(e.target.files[0]);
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!selectedFile) return;

    setUploading(true);
    setUploadError(null);

    try {
      await uploadFile(selectedFile);
      setSelectedFile(null);
      e.target.reset();

    } catch (err) {
      console.error(err);
      setUploadError(err.message || "An unknown error occurred during file upload.");

    } finally {
      const currentUser = await getProfile();
      setFiles(currentUser.files || []);
      setUploading(false);
    }
  };

  const handleIndexFile = async (file) => {
    if (!file || !file.id) return;

    setFiles((prev) =>
      prev.map((f) =>
        f.id === file.id ? { ...f, status: "indexing" } : f
      )
    );

    try {
      const result = await indexFile(file.id);
      alert(`File indexed successfully: ${result.chunks_created} chunks created`);

      const currentUser = await getProfile();
      setFiles(currentUser.files || []);
    } catch (err) {
      console.error("Indexing failed:", err);
      alert(`Indexing failed: ${err.message}`);
    }
  };

  const handleAsk = async (e) => {
    e.preventDefault();
    setAskError(null);

    if (!input.trim()) {
      setAskError("Please enter a question.");
      return;
    }

    try {
      const response = await askNew(input);
      setInput("");
      navigate(`/chat/${response.conversation_id}`);
    } catch (err) {
      console.error("Failed to ask question:", err);
      setAskError(err.response?.data?.detail || "Failed to ask question. Please try again.");
    }
  };

  const loadMetrics = async () => {
    try {
      const data = await getMetrics();
      setMetrics(data);
    } catch (err) {
      setMetricsError(err.message);
    }
};
  if (loading) return <p>Loading...</p>;
  if (error) return <p>Error: {error}</p>;
  if (!user) return <p>Please log in</p>;

  return (
    <div>
      {/* Top Bar */}
      <div className="top-bar">
        <h1>GuideLY</h1>
        <div>
          <button onClick={handleLogout}>Logout</button>
        </div>
      </div>

      {/* Main Profile Content */}
      <div className="profile-content">
        <h2>Welcome, {user.username}</h2>

        <form className="file-upload-form" onSubmit={handleAsk}>
          <input
            type="text"
            placeholder="Ask a question..."
            value={input}
            onChange={(e) => {
              setInput(e.target.value);
              setAskError(null); // clear error immediately
            }}
          />
          <button type="submit">Ask</button>
        </form>

        {askError && (
          <div className="ask-error-banner">
            ⚠ {askError}
          </div>
        )}

        <div className="user-chat-section">
          <ul className="conversation-list">
            {conversations.length === 0 ? (
              <li className="conversation-item no-history">
                <div className="conversation-meta">No chat history yet.</div>
              </li>
            ) : (
              conversations.map((conv) => (
                <li
                  key={conv.id}
                  className="conversation-item"
                  onClick={() => navigate(`/chat/${conv.id}`)}
                  style={{ cursor: "pointer" }}
                >
                  <div className="conversation-title">{conv.title}</div>
                  <div className="conversation-meta">
                    Last activity: {conv.last_activity}
                  </div>
                </li>
              ))
            )}
          </ul>
        </div>

        <div className="admin-file-section">
          <h3>All Files in DB</h3>
          
          {uploadError && (
            <div style="ask-error-banner">
              ⚠ Upload Failed: {uploadError}
            </div>
          )}

          {user.user_type === "admin" && (
            <form onSubmit={handleUpload} className="file-upload-form">
              <input type="file" onChange={handleFileChange} />
              <button type="submit" disabled={uploading}>
                {uploading ? "Uploading..." : "Upload File"}
              </button>
            </form>
          )}

          <ul className="file-list">
            {files.map((file) => {
              let statusClass = "";
              if (file.status === "pending") statusClass = "status-pending";
              else if (file.status === "indexed") statusClass = "status-indexed";
              else if (file.status === "failed") statusClass = "status-failed";
              else if (file.status === "indexing") statusClass = "status-indexing";

              return (
                <li key={file.id} className="file-item">
                  <div className="file-info">
                    <a href={`/edit-file/${file.id}`} className="file-link">
                      {file.filename}
                    </a>
                    <span className={statusClass}>
                      Status: {file.status} | User ID: {file.user_id} | Upload:{" "}
                      {new Date(file.upload_date).toLocaleString()}
                    </span>
                  </div>
                  {user.user_type === "admin" && (
                    <button
                      className="file-index-btn"
                      onClick={() => handleIndexFile(file)}
                      disabled={file.status === "indexing" || file.status === "indexed"}
                    >
                      {file.status === "indexing" ? "Indexing..." : "Index"}
                    </button>
                  )}
                </li>
              );
            })}
          </ul>
        </div>

        {user.user_type === "admin" && (
          <div className="admin-metrics-section">
            <h3>System Metrics</h3>

            {metricsError && (
              <p className="error">Error loading metrics: {metricsError}</p>
            )}

            {!metrics ? (
              <p>Loading metrics...</p>
            ) : (
              <div className="metrics-grid">
                <div className="metric-box">
                  <h4>Users</h4>
                  <p>{metrics.counts.users}</p>
                </div>

                <div className="metric-box">
                  <h4>Files</h4>
                  <p>{metrics.counts.files}</p>
                </div>

                <div className="metric-box">
                  <h4>Chunks</h4>
                  <p>{metrics.counts.chunks}</p>
                </div>

                <div className="metric-box">
                  <h4>Questions</h4>
                  <p>{metrics.counts.questions}</p>
                </div>

                <div className="metric-box">
                  <h4>Conversations</h4>
                  <p>{metrics.counts.conversations}</p>
                </div>

                {/* Relevance Metrics */}
                <div className="metric-box">
                  <h4>Relevance Metric</h4>
                  <p>
                    {metrics.relevance.relevance_percentage.toFixed(2)}%
                  </p>
                </div>

                {/* Average Answer Time */}
                <div className="metric-box">
                  <h4>Average Answer Time</h4>
                  <p>{metrics.average_answer_time_seconds.toFixed(2)} secs</p>
                </div>
              </div>
            )}

            {metrics && (
              <div className="metrics-timestamp">
                Last Updated: {new Date(metrics.timestamp).toLocaleString()}
              </div>
            )}
            

            <button onClick={loadMetrics} className="reload-btn">
              Refresh Metrics
            </button>
          </div>
        )}

      </div>
    </div>
  );
}
