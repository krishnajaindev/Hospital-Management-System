const AUTH_KEY = "hms-auth";

export function saveAuth(data) {
  localStorage.setItem(AUTH_KEY, JSON.stringify(data));
  window.dispatchEvent(new Event("auth-changed"));
}

export function clearAuth() {
  localStorage.removeItem(AUTH_KEY);
  window.dispatchEvent(new Event("auth-changed"));
}

export function getAuthState() {
  const rawValue = localStorage.getItem(AUTH_KEY);
  if (!rawValue) {
    return { token: "", user: null };
  }

  try {
    return JSON.parse(rawValue);
  } catch {
    return { token: "", user: null };
  }
}

export function getToken() {
  return getAuthState().token || "";
}

export function getUser() {
  return getAuthState().user || null;
}

export function updateUser(patch) {
  const authState = getAuthState();
  if (!authState.user) {
    return;
  }

  saveAuth({
    ...authState,
    user: {
      ...authState.user,
      ...patch
    }
  });
}

export function roleHome(role) {
  if (role === "admin") {
    return "/admin";
  }
  if (role === "doctor") {
    return "/doctor";
  }
  if (role === "patient") {
    return "/patient";
  }
  return "/login";
}
