import React, { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { getAnnotatedFileContent, saveEditedFileContent, logoutUser } from "../services/api";

export default function EditFile({ user, setUser }) {
  const { fileId } = useParams();
  const navigate = useNavigate();
  
  const [content, setContent] = useState("");
  const [filename, setFilename] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    async function fetchFile() {
      try {
        setLoading(true);
        const result = await getAnnotatedFileContent(fileId);
        setContent(result.content);
        setFilename(result.filename);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }

    fetchFile();
  }, [fileId]);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await saveEditedFileContent(fileId, content);
      alert("File saved successfully and flagged for re-indexing!");
      navigate("/profile"); 
    } catch (err) {
      console.error(err);
      alert("Failed to save file: " + err.message);
    } finally {
      setSaving(false);
    }
  };

  const handleLogout = async () => {
    try {
      await logoutUser();
      setUser(null);
      navigate("/login");
    } catch (err) {
      console.error("Logout failed:", err);
    }
  };

  if (loading) return <p>Loading file...</p>;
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

        <div className="profile-content">
        <h2>Editing: {filename}</h2>
        <form onSubmit={handleSave} className="edit-file-form">
            <textarea
            className="edit-file-textarea"
            value={content}
            onChange={(e) => setContent(e.target.value)}
            rows={30}
            />

            {user.user_type === "admin" && (
              <div className="edit-file-buttons">
                <button type="submit" className="save-btn" disabled={saving}>
                    {saving ? "Saving..." : "Save File"}
                </button>
                <button
                    type="button"
                    className="cancel-btn"
                    onClick={() => navigate("/profile")}
                >
                    Cancel
                </button>
              </div>
            )}
        </form>
        </div>
    </div>
    );
}
