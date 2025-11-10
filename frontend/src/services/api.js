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


export async function getFiles() {
  const response = await fetch(`${API_URL}/profile/files`, {
    method: "GET",
    credentials: "include",
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    throw new Error(err.detail || "Failed to fetch files");
  }

  return response.json();
}

export async function getConversations() {
  const response = await fetch(`${API_URL}/profile/conversations`, {
    method: "GET",
    credentials: "include",
  });

  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    throw new Error(err.detail || "Failed to fetch conversations");
  }

  return response.json();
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

