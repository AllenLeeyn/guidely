import React, { useEffect, useState } from "react";
import { getProfile, logoutUser, uploadFile, indexFile, askNew } from "../services/api";
import { useNavigate } from "react-router-dom";

export default function ProfilePage({ user, setUser }) {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const [conversations, setConversations] = useState([]);
  const [files, setFiles] = useState([]);
  const [selectedFile, setSelectedFile] = useState(null); 
  const [uploading, setUploading] = useState(false);
  const [input, setInput] = useState("");
  const [askError, setAskError] = useState(null);

  const navigate = useNavigate();

  useEffect(() => {
    async function fetchData() {
      try {
        setLoading(true);
        const currentUser = await getProfile();
        setUser(currentUser);

        setConversations(currentUser.conversations || []);

        if (currentUser.user_type === "admin") {
          setFiles(currentUser.files || []);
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
    }
  };

  const handleFileChange = (e) => {
    setSelectedFile(e.target.files[0]);
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!selectedFile) return;

    setUploading(true);
    try {
      await uploadFile(selectedFile);
      setSelectedFile(null);
      e.target.reset();

      const currentUser = await getProfile();
      setFiles(currentUser.files || []);
    } catch (err) {
      console.error(err);
    } finally {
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

        {user.user_type === "admin" && (
          <div className="admin-file-section">
            <h3>All Files in DB</h3>
            <form onSubmit={handleUpload} className="file-upload-form">
              <input type="file" onChange={handleFileChange} />
              <button type="submit" disabled={uploading}>
                {uploading ? "Uploading..." : "Upload File"}
              </button>
            </form>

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
                    <button
                      className="file-index-btn"
                      onClick={() => handleIndexFile(file)}
                      disabled={file.status === "indexing" || file.status === "indexed"}
                    >
                      {file.status === "indexing" ? "Indexing..." : "Index"}
                    </button>
                  </li>
                );
              })}
            </ul>
          </div>
        )}
        
      </div>
    </div>
  );
}
