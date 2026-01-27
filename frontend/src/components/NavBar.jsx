import React from "react";
import { Layout, Menu } from "antd";
import { Link, useLocation } from "react-router-dom";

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

export default function NavBar() {
  const location = useLocation();
  const selectedKey = items.some((item) => item.key === location.pathname)
    ? location.pathname
    : "/dashboard";

  return (
    <Header className="nav-bar">
      <div className="nav-brand">Sakti</div>
      <Menu
        mode="horizontal"
        selectedKeys={[selectedKey]}
        items={items}
        className="nav-menu"
      />
    </Header>
  );
}
