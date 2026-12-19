
import React, { useState } from "react";
import { createRoot } from "react-dom/client";

import App from "./App";
import AdminLogin from "./AdminLogin";
import AdminDashboard from "./AdminDashboard";

import "./index.css";

function MainApp() {
  const [token, setToken] = useState(
    localStorage.getItem("admin_token")
  );

  const isAdminPage = window.location.pathname === "/admin";

  const handleLogin = (newToken) => {
    localStorage.setItem("admin_token", newToken);
    setToken(newToken);
  };

  const handleLogout = () => {
    localStorage.removeItem("admin_token");
    setToken(null);
  };

  if (isAdminPage) {
    return token ? (
      <AdminDashboard
        token={token}
        onLogout={handleLogout}
      />
    ) : (
      <AdminLogin onLogin={handleLogin} />
    );
  }

  return <App />;
}
console.log("SMART XEROX MAIN.JSX EXECUTED");
createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <MainApp />
  </React.StrictMode>
);
