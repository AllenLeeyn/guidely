import React, { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { askContinue, getProfile, getConversationHistory, logoutUser } from "../services/api";

export default function Chat({ user, setUser }) {
  const navigate = useNavigate();

  const { conversationId } = useParams();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");

  // Load conversation history
  useEffect(() => {
    async function fetchData() {
      try {
        // Ensure user is loaded
        if (!user) {
          const currentUser = await getProfile();
          setUser(currentUser);
        }

        // Fetch conversation history
        const conversation = await getConversationHistory(conversationId);

        // Flatten conversation into chat messages
        const chatMessages = [];
        conversation.forEach((q) => {
          chatMessages.push({ role: "user", content: q.question });
          chatMessages.push({ role: "assistant", content: q.answer });

          // Optionally include chunk snippets
          q.chunks?.forEach((chunk) => {
            chatMessages.push({ role: "assistant", content: `Reference: ${chunk.snippet}` });
          });
        });

        setMessages(chatMessages);
        setLoading(false);
      } catch (err) {
        setError(err.message);
        setLoading(false);
      }
    }

    fetchData();
  }, [conversationId, user, setUser]);


    const handleLogout = async () => {
      try {
        await logoutUser();
        setUser(null);
        navigate("/login");
      } catch (err) {
        console.error("Logout failed:", err);
      }
    };

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim()) return;

    try {
      const response = await askContinue(conversationId, input);
      // Append new user question and assistant answer
      setMessages((prev) => [
        ...prev,
        { role: "user", content: input },
        { role: "assistant", content: response.answer },
      ]);
      setInput("");
    } catch (err) {
      console.error("Failed to send message:", err);
    }
  };

  if (loading) return <p>Loading chat...</p>;
  if (error) return <p>Error: {error}</p>;

    return (
    <div className="chat-page">
        <div className="top-bar">
        <h1>GuideLY</h1>
        {user && (
            <div className="top-bar-actions">
            <span>Welcome, {user.username}</span>
            <button onClick={handleLogout}>Logout</button>
            </div>
        )}
        </div>

        <div className="chat-window">
        {messages.map((msg, index) => (
            <div
            key={index}
            className={`chat-message ${msg.role === "user" ? "user-message" : "assistant-message"}`}
            >
            {msg.content}
            </div>
        ))}
        </div>

        <form className="chat-input" onSubmit={handleSend}>
        <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Type your message..."
        />
        <button type="submit">Send</button>
        </form>
    </div>
    );
}