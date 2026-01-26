import React from "react";
import { Layout } from "antd";
import { Navigate, Route, Routes } from "react-router-dom";
import NavBar from "./components/NavBar.jsx";
import Chatbot from "./components/Chatbot.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import News from "./pages/News.jsx";
import Articles from "./pages/Articles.jsx";
import Intelligence from "./pages/Intelligence.jsx";
import Hunts from "./pages/Hunts.jsx";
import Reports from "./pages/Reports.jsx";
import Sources from "./pages/Sources.jsx";
import Watchlist from "./pages/Watchlist.jsx";
import Audit from "./pages/Audit.jsx";
import Admin from "./pages/Admin.jsx";
import Login from "./pages/Login.jsx";

const { Content } = Layout;

export default function App() {
  return (
    <Layout className="app-shell">
      <NavBar />
      <Content>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/news" element={<News />} />
          <Route path="/articles" element={<Articles />} />
          <Route path="/intelligence" element={<Intelligence />} />
          <Route path="/hunts" element={<Hunts />} />
          <Route path="/reports" element={<Reports />} />
          <Route path="/sources" element={<Sources />} />
          <Route path="/watchlist" element={<Watchlist />} />
          <Route path="/audit" element={<Audit />} />
          <Route path="/admin" element={<Admin />} />
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </Content>
      <Chatbot />
    </Layout>
  );
}
