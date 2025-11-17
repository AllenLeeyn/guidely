const API_URL = "http://localhost:8000/api"; // FastAPI backend

// ----------------------------
// Login
// ----------------------------
export async function loginUser(username, password) {
  const response = await fetch(`${API_URL}/auth/login`, {
    method: "POST",
    credentials: "include", // important for cookies
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ username, password }),
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    throw new Error(err.detail || "Login failed");
  }

  return response.json();
}

// ----------------------------
// Logout
// ----------------------------
export async function logoutUser() {
  const response = await fetch(`${API_URL}/auth/logout`, {
    method: "POST",
    credentials: "include",
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    throw new Error(err.detail || "Logout failed");
  }

  return response.json();
}

// ----------------------------
// Check Session
// ----------------------------
export async function checkSession() {
  const response = await fetch(`${API_URL}/auth/check`, {
    method: "GET",
    credentials: "include", // important! sends cookie automatically
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    throw new Error(err.detail || "Session invalid");
  }

  return response.json(); // returns user info
}

// ----------------------------
// Signup
// ----------------------------
export async function signupUser({ username, email, password }) {
  const response = await fetch(`${API_URL}/auth/signup`, {
    method: "POST",
    credentials: "include", // optional, in case you want auto-login after signup
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ username, email, password }),
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    throw new Error(err.detail || "Signup failed");
  }

  return response.json(); // returns user info
}

// ----------------------------
// Get Profile
// ----------------------------
export async function getProfile() {
  const response = await fetch(`${API_URL}/profile`, {
    method: "GET",
    credentials: "include", // send cookies automatically
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    throw new Error(err.detail || "Failed to fetch profile");
  }

  return response.json();
}

// ----------------------------
// File Upload
// ----------------------------
export async function uploadFile(file) {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_URL}/file/upload`, {
    method: "POST",
    credentials: "include",
    body: formData,
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    throw new Error(err.detail || "File upload failed");
  }

  return response.json(); // returns uploaded file info
}

// ----------------------------
// File Indexing (Chunking + Embedding + Indexing)
// ----------------------------
export async function indexFile(fileId) {
  const response = await fetch(`${API_URL}/file/index/${fileId}`, {
    method: "POST",
    credentials: "include",
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    throw new Error(err.detail || "File indexing failed");
  }

  return response.json(); // returns chunking result
}

// ----------------------------
// Get Annotated File Content for Editing
// ----------------------------
export async function getAnnotatedFileContent(fileId) {
  const response = await fetch(`${API_URL}/file/edit/${fileId}`, {
    method: "GET",
    credentials: "include",
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    throw new Error(err.detail || "Failed to fetch annotated file");
  }

  return response.json(); // returns { file_id, filename, content }
}

// ----------------------------
// Save Edited File Content
// ----------------------------
export async function saveEditedFileContent(fileId, editedContent) {
  const response = await fetch(`${API_URL}/file/edit/${fileId}`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ content: editedContent }),
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    throw new Error(err.detail || "Failed to save edited file");
  }

  return response.json(); // returns { file_id, filename, status, version, message }
}

// ----------------------------
// Get Conversation History
// ----------------------------
export async function getConversationHistory(conversationId) {
  const response = await fetch(`${API_URL}/ask/${conversationId}`, {
    method: "GET",
    credentials: "include", // send cookies automatically
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    throw new Error(err.detail || "Failed to fetch conversation history");
  }

  return response.json(); // returns array of QuestionWithChunks
}

// ----------------------------
// Ask: Start New Conversation
// ----------------------------
export async function askNew(question) {
  const response = await fetch(`${API_URL}/ask/new`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ question }),
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    throw new Error(err.detail || "Failed to submit question");
  }

  return response.json();  // returns AskResponse
}


// ----------------------------
// Ask: Continue Conversation
// ----------------------------
export async function askContinue(conversationId, question) {
  const response = await fetch(`${API_URL}/ask/${conversationId}`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ question }),
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    throw new Error(err.detail || "Failed to submit follow-up question");
  }

  return response.json(); // returns AskResponse
}

// ----------------------------
// Get Application Metrics (Admin Only)
// ----------------------------
export async function getMetrics() {
  const response = await fetch(`${API_URL}/auth/metrics`, {
    method: "GET",
    credentials: "include", // send admin session cookie
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    throw new Error(err.detail || "Failed to fetch metrics");
  }

  return response.json(); // returns { timestamp, counts: { users, files, chunks, questions, conversations }}
}
