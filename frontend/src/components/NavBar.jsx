import React from "react";
import { Layout, Menu } from "antd";
import { Link, useLocation } from "react-router-dom";

const { Header } = Layout;

const items = [
  { key: "/dashboard", label: <Link to="/dashboard">Dashboard</Link> },
  { key: "/news", label: <Link to="/news">News</Link> },
  { key: "/articles", label: <Link to="/articles">Articles</Link> },
  { key: "/intelligence", label: <Link to="/intelligence">Intelligence</Link> },
  { key: "/hunts", label: <Link to="/hunts">Hunts</Link> },
  { key: "/reports", label: <Link to="/reports">Reports</Link> },
  { key: "/sources", label: <Link to="/sources">Sources</Link> },
  { key: "/watchlist", label: <Link to="/watchlist">Watchlist</Link> },
  { key: "/audit", label: <Link to="/audit">Audit</Link> },
  { key: "/admin", label: <Link to="/admin">Admin</Link> }
];

export default function NavBar() {
  const location = useLocation();
  const selectedKey = items.some((item) => item.key === location.pathname)
    ? location.pathname
    : "/dashboard";

  return (
    <Header
      style={{
        background: "rgba(10, 15, 31, 0.9)",
        borderBottom: "1px solid #1f2937",
        position: "sticky",
        top: 0,
        zIndex: 10
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: 24 }}>
        <div style={{ fontWeight: 700, letterSpacing: 1 }}>SAKTI</div>
        <Menu
          theme="dark"
          mode="horizontal"
          selectedKeys={[selectedKey]}
          items={items}
          style={{ background: "transparent", flex: 1 }}
        />
      </div>
    </Header>
  );
}
