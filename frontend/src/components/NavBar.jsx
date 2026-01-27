import React, { useContext } from "react";
import { Layout, Menu, Space, Switch } from "antd";
import { Link, useLocation } from "react-router-dom";
import { ThemeContext } from "../context/ThemeContext.jsx";
import { BulbOutlined, MoonOutlined } from "@ant-design/icons";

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
  const { theme, toggleTheme } = useContext(ThemeContext);
  if (location.pathname === "/login") {
    return null;
  }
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
