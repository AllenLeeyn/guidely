import React, { useEffect, useState } from "react";
import { Routes, Route, Navigate } from "react-router-dom";
import Login from "./pages/Login";
import Signup from "./pages/Signup";
import ProfilePage from "./pages/Profile";
import EditFile from "./pages/EditFile";
import Chat from "./pages/Chat";
import { checkSession } from "./services/api";

function App() {
  const [loading, setLoading] = useState(true);
  const [user, setUser] = useState(null);

  useEffect(() => {
    async function validateSession() {
      try {
        const userData = await checkSession();
        setUser(userData);
      } catch {
        setUser(null);
      } finally {
        setLoading(false);
      }
    }

    validateSession();
  }, []);

  if (loading) return <div>Loading...</div>;

  return (
    <Routes>
      <Route 
        path="/login" 
        element={user ? <Navigate to="/profile" /> : <Login setUser={setUser} />} 
      />
      <Route 
        path="/signup" 
        element={user ? <Navigate to="/profile" /> : <Signup setUser={setUser} />} 
      />
      <Route 
        path="/profile" 
        element={user ? <ProfilePage user={user} setUser={setUser} /> : <Navigate to="/login" />} 
      />
      <Route 
        path="/edit-file/:fileId" 
        element={user ? <EditFile user={user} setUser={setUser} /> : <Navigate to="/login" />} 
      />
      <Route 
        path="/chat/:conversationId"
        element={user ? <Chat user={user} setUser={setUser} /> : <Navigate to="/login" />}
      />
      <Route path="*" element={<Navigate to={user ? "/profile" : "/login"} />} />
    </Routes>
  );
}

export default App;