import React, { useContext, useEffect, useMemo } from "react";
import { Layout, Menu, Space, Switch } from "antd";
import { Link, useLocation } from "react-router-dom";
import { ThemeContext } from "../context/ThemeContext.jsx";
import { BulbOutlined, MoonOutlined } from "@ant-design/icons";
import { useAuthStore } from "../store/auth";
import { getMyPermissions } from "../api/users";

const { Header } = Layout;

const items = [
  { key: "/dashboard", label: <Link to="/dashboard">Operations</Link> },
  { key: "/news", label: <Link to="/news">News & Feeds</Link> },
  { key: "/articles", label: <Link to="/articles">Articles</Link> },
  { key: "/intelligence", label: <Link to="/intelligence">Intelligence</Link> },
  { key: "/hunts", label: <Link to="/hunts">Threat Hunts</Link> },
  { key: "/reports", label: <Link to="/reports">Reports</Link> },
  { key: "/sources", label: <Link to="/sources">Sources</Link> },
  { key: "/watchlist", label: <Link to="/watchlist">Watchlist</Link> },
  { key: "/audit", label: <Link to="/audit">Audit Logs</Link> },
  { key: "/admin", label: <Link to="/admin">Admin</Link> }
];

const pageKeyByPath = {
  "/dashboard": "dashboard",
  "/news": "news",
  "/articles": "articles",
  "/intelligence": "intelligence",
  "/hunts": "hunts",
  "/reports": "reports",
  "/sources": "sources",
  "/watchlist": "watchlist",
  "/audit": "audit",
  "/admin": "admin"
};

export default function NavBar() {
  const location = useLocation();
  const { theme, toggleTheme } = useContext(ThemeContext);
  const accessToken = useAuthStore((s) => s.accessToken);
  const permissions = useAuthStore((s) => s.permissions);
  const setPermissions = useAuthStore((s) => s.setPermissions);

  if (location.pathname === "/login") {
    return null;
  }

  useEffect(() => {
    const run = async () => {
      if (!accessToken || permissions) return;
      try {
        const perms = await getMyPermissions();
        setPermissions(perms);
      } catch (err) {
        // ignore; ProtectedRoute will still enforce access.
      }
    };
    run();
  }, [accessToken, permissions, setPermissions]);

  const visibleItems = useMemo(() => {
    if (!permissions?.accessible_pages) return items;
    const allowed = new Set(permissions.accessible_pages);
    return items.filter((it) => allowed.has(pageKeyByPath[it.key]));
  }, [permissions]);

  const selectedKey = visibleItems.some((item) => item.key === location.pathname)
    ? location.pathname
    : (visibleItems[0]?.key || "/news");

  return (
    <Header className="nav-bar">
      <div className="nav-brand">Sakti</div>
      <Menu
        mode="horizontal"
        selectedKeys={[selectedKey]}
        items={visibleItems}
        className="nav-menu"
      />
      <Space>
        <Switch
          checked={theme === "dark"}
          onChange={toggleTheme}
          checkedChildren={<MoonOutlined />}
          unCheckedChildren={<BulbOutlined />}
        />
      </Space>
    </Header>
  );
}
