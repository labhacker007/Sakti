import React from "react";
import { Layout } from "antd";
import { Navigate, Route, Routes } from "react-router-dom";
import NavBar from "./components/NavBar.jsx";
import Chatbot from "./components/Chatbot.jsx";
import ProtectedRoute from "./components/ProtectedRoute.jsx";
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
import Unauthorized from "./pages/Unauthorized.jsx";

const { Content } = Layout;

export default function App() {
  return (
    <Layout className="app-shell">
      <NavBar />
      <Content>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/unauthorized" element={<Unauthorized />} />
          <Route
            path="/dashboard"
            element={
              <ProtectedRoute requiredPage="dashboard">
                <Dashboard />
              </ProtectedRoute>
            }
          />
          <Route
            path="/news"
            element={
              <ProtectedRoute requiredPage="news">
                <News />
              </ProtectedRoute>
            }
          />
          <Route
            path="/articles"
            element={
              <ProtectedRoute requiredPage="articles">
                <Articles />
              </ProtectedRoute>
            }
          />
          <Route
            path="/intelligence"
            element={
              <ProtectedRoute requiredPage="intelligence">
                <Intelligence />
              </ProtectedRoute>
            }
          />
          <Route
            path="/hunts"
            element={
              <ProtectedRoute requiredPage="hunts">
                <Hunts />
              </ProtectedRoute>
            }
          />
          <Route
            path="/reports"
            element={
              <ProtectedRoute requiredPage="reports">
                <Reports />
              </ProtectedRoute>
            }
          />
          <Route
            path="/sources"
            element={
              <ProtectedRoute requiredPage="sources">
                <Sources />
              </ProtectedRoute>
            }
          />
          <Route
            path="/watchlist"
            element={
              <ProtectedRoute requiredPage="watchlist">
                <Watchlist />
              </ProtectedRoute>
            }
          />
          <Route
            path="/audit"
            element={
              <ProtectedRoute requiredPage="audit">
                <Audit />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin"
            element={
              <ProtectedRoute requiredPage="admin">
                <Admin />
              </ProtectedRoute>
            }
          />
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </Content>
      <Chatbot />
    </Layout>
  );
}
