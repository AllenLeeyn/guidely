import React, { useEffect, useState } from "react";
import { getProfile, getConversations, logoutUser } from "../services/api";
import { useNavigate } from "react-router-dom";

export default function ProfilePage({ user, setUser }) {
  const [files, setFiles] = useState([]);
  const [conversations, setConversations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const navigate = useNavigate();

  useEffect(() => {
    async function fetchData() {
      try {
        const currentUser = await getProfile();
        setUser(currentUser);

        if (currentUser.user_type === "admin") {
          //const allFiles = await getFiles(); // Fetch all files for admin
          //setFiles(allFiles);
        } else {
          //const userConversations = await getConversations();
          //setConversations(userConversations);
        }

        setLoading(false);
      } catch (err) {
        setError(err.message);
        setLoading(false);
      }
    }

    fetchData();
  }, []);

  const handleLogout = async () => {
    try {
      await logoutUser();
      setUser(null);
      navigate("/login");
    } catch (err) {
      console.error("Logout failed:", err);
    }
  };

  if (loading) return <p>Loading...</p>;
  if (error) return <p>Error: {error}</p>;
  if (!user) return <p>Please log in</p>;

  return (
    <div>
      {/* Top Bar */}
      <div className="top-bar">
        <h1>Guidely</h1>
        <div>
          <button onClick={handleLogout}>Logout</button>
        </div>
      </div>

      {/* Main Profile Content */}
      <div style={{ padding: "20px" }}>
        <h2>Welcome, {user.username}</h2>

        {user.user_type === "admin" ? (
          <div>
            <h3>All Files in DB</h3>
            <ul>
              {files.map((file) => (
                <li key={file.id}>
                  {file.filename} - {file.status} - User ID: {file.user_id}
                </li>
              ))}
            </ul>
          </div>
        ) : (
          <div>
            <h3>Your Conversations</h3>
            <ul>
              {conversations.map((conv) => (
                <li key={conv.id}>
                  {conv.title} - Last activity: {conv.last_activity}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}
