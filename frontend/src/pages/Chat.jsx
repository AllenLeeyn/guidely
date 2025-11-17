import React, { useEffect, useState, useRef } from "react";
import { marked } from 'marked';
import { useParams, useNavigate } from "react-router-dom";
import { askContinue, getProfile, getConversationHistory, logoutUser } from "../services/api";

const formatReferences = (chunks) => {
  if (!chunks || chunks.length === 0) return "";
  
  // Format each snippet for a clean, bulleted list
  const referenceList = chunks.map(chunk => `* ${chunk.snippet}`).join('\n');

  return `\n\n---\n\n**Sources Used:**\n${referenceList}`;
};

export default function Chat({ user, setUser }) {
  const navigate = useNavigate();
  const messagesEndRef = useRef(null);

  const { conversationId } = useParams();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [isSending, setIsSending] = useState(false);

  // Auto-scroll to the bottom of the chat window
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };
  useEffect(scrollToBottom, [messages]);
  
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
          
          // Merge answer and formatted references
          const references = formatReferences(q.chunks);
          const assistantContent = q.answer + references;

          chatMessages.push({ role: "assistant", content: assistantContent });
        });

        setMessages(chatMessages);
        setLoading(false);
      }  catch (err) {
        console.error("Failed to load conversation:", err);
        setError("Failed to load conversation. Please try again.");
        setMessages((prev) => [
          ...prev,
          { role: "assistant", content: "⚠ Error: Failed to load conversation from server." },
        ]);
      } finally {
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
        const messageToSend = input.trim();
        if (!messageToSend || isSending) return;

        // 1. Optimistically append user message
        setMessages((prev) => [...prev, { role: "user", content: messageToSend }]);
        setInput("");
        setIsSending(true);

        try {
          const response = await askContinue(conversationId, messageToSend);
          
          // 2. Format and append assistant's full response (answer + references)
          const references = formatReferences(response.chunks);
          const assistantContent = response.answer + references;

          setMessages((prev) => [
            ...prev,
            { role: "assistant", content: assistantContent },
          ]);
          
        } catch (err) {
          console.error("Failed to send message:", err);
          setMessages((prev) => [
            ...prev,
            { role: "assistant", content: `⚠ Error: Failed to get response from server. ${err.message}` },
          ]);
        } finally {
          setIsSending(false);
        }
      };

  if (loading) return <p>Loading chat...</p>;
  if (error) return <p>Error: {error}</p>;
  
return (
    // Applied .chat-page, which sets the width based on responsive rules
    <div className="chat-page">

      {/* Top Bar - Used fixed position in CSS, no need for complex wrapper */}
      <div className="top-bar">
        <h1>GuideLY</h1>
        {user && (
          <div className="top-bar-actions">
            <button onClick={() => navigate("/profile")}>Back to Profile</button>
            <button onClick={handleLogout}>Logout</button>
          </div>
        )}
      </div>

      {/* Chat Window */}
      <div className="chat-window">
        {messages.map((msg, index) => (
          <div
            key={index}
            className={`chat-message ${
              msg.role === "user"
                ? "user-message"
                : msg.role === "assistant"
                ? "assistant-message"
                : msg.role === "error"
                ? "error-message"
                : ""
            }`}
          >
            {/* Render markdown only for assistant and error messages */}
            {msg.role === "assistant" || msg.role === "error" ? (
              <div
                className="bubble"
                dangerouslySetInnerHTML={{ __html: marked.parse(msg.content) }}
              />
            ) : (
              <div className="bubble">{msg.content}</div>
            )}
          </div>
        ))}
        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      {/* Use the new .inline-form-group structure here */}
      <form className="file-upload-form inline-form-group" onSubmit={handleSend}>
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={isSending ? "Waiting for response..." : "Type your message..."}
          disabled={isSending}
        />
        <button type="submit" disabled={!input.trim() || isSending}>
          {isSending ? "Sending..." : "Send"}
        </button>
      </form>
    </div>
  );
}