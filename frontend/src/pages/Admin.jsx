import React, { useMemo, useState } from "react";
import {
  Badge,
  Button,
  Card,
  Col,
  Divider,
  InputNumber,
  Row,
  Statistic,
  Switch,
  Tabs,
  Tag
} from "antd";
import {
  CloudServerOutlined,
  DatabaseOutlined,
  LockOutlined,
  RadarChartOutlined,
  SettingOutlined,
  ThunderboltOutlined,
  ToolOutlined
} from "@ant-design/icons";

const stats = [
  { label: "Users", value: 7 },
  { label: "Feed Sources", value: 20 },
  { label: "Articles", value: 850 },
  { label: "Hunts", value: 41 },
  { label: "Active Connectors", value: "0 / 6" },
  { label: "Reports", value: 0 }
];

const retentionDefaults = [
  { key: "Articles", days: 90 },
  { key: "IOCs", days: 180 },
  { key: "TTPs", days: 365 },
  { key: "Hunts", days: 180 },
  { key: "Reports", days: 730 },
  { key: "Audit Logs", days: 365 }
];

export default function Admin() {
  const [activeStat, setActiveStat] = useState(null);
  const [retention, setRetention] = useState(retentionDefaults);
  const [authSettings, setAuthSettings] = useState({
    saml: false,
    mfa: true
  });
  const [notifications, setNotifications] = useState({
    email: false,
    slack: false,
    servicenow: false
  });
  const [features, setFeatures] = useState({
    watchlist: true,
    debug: false
  });

  const retentionCards = useMemo(
    () =>
      retention.map((item) => (
        <Col key={item.key} xs={24} md={8} lg={4}>
          <Card className="admin-tile" size="small">
            <div style={{ fontWeight: 600 }}>{item.key}</div>
            <div style={{ display: "flex", gap: 8, alignItems: "center", marginTop: 8 }}>
              <InputNumber
                min={1}
                max={3650}
                value={item.days}
                onChange={(value) => {
                  setRetention((prev) =>
                    prev.map((entry) =>
                      entry.key === item.key ? { ...entry, days: value || 0 } : entry
                    )
                  );
                }}
              />
              <span style={{ color: "#94a3b8", fontSize: 12 }}>days</span>
            </div>
          </Card>
        </Col>
      )),
    [retention]
  );

  return (
    <div className="page admin-page">
      <div className="admin-header">
        <div>
          <h1>Admin Dashboard</h1>
          <div className="admin-subtitle">System controls, platform health, and governance.</div>
        </div>
        <Button icon={<SettingOutlined />}>Refresh</Button>
      </div>

      <Tabs
        defaultActiveKey="overview"
        items={[
          { key: "overview", label: "Overview" },
          { key: "genai", label: "GenAI" },
          { key: "scheduler", label: "Job Scheduler" },
          { key: "access", label: "Access Management" },
          { key: "configuration", label: "Configuration" },
          { key: "lab", label: "GenAI Lab" },
          { key: "knowledge", label: "Knowledge Base" },
          { key: "docs", label: "Documentation" }
        ]}
      />

      <div className="admin-section">
        <div className="section-title">System Statistics</div>
        <Row gutter={[16, 16]}>
          {stats.map((stat) => (
            <Col xs={12} md={8} lg={4} key={stat.label}>
              <Card
                className={`admin-tile ${activeStat === stat.label ? "active" : ""}`}
                hoverable
                onClick={() => setActiveStat(stat.label)}
              >
                <Statistic title={stat.label} value={stat.value} />
              </Card>
            </Col>
          ))}
        </Row>
      </div>

      <Divider />

      <div className="admin-section">
        <div className="section-title">System Health</div>
        <Row gutter={[16, 16]}>
          <Col xs={24} md={8}>
            <Card className="admin-tile">
              <div className="health-row">
                <DatabaseOutlined />
                <div>
                  <div className="health-title">Database</div>
                  <div className="health-subtitle">PostgreSQL</div>
                </div>
              </div>
              <Tag color="green">Connected</Tag>
            </Card>
          </Col>
          <Col xs={24} md={8}>
            <Card className="admin-tile">
              <div className="health-row">
                <CloudServerOutlined />
                <div>
                  <div className="health-title">GenAI</div>
                  <div className="health-subtitle">6 models available</div>
                </div>
              </div>
              <Tag color="green">Ollama</Tag>
            </Card>
          </Col>
          <Col xs={24} md={8}>
            <Card className="admin-tile">
              <div className="health-row">
                <ToolOutlined />
                <div>
                  <div className="health-title">Scheduler</div>
                  <div className="health-subtitle">7 jobs configured</div>
                </div>
              </div>
              <Tag color="green">Running</Tag>
            </Card>
          </Col>
        </Row>
        <div style={{ marginTop: 12 }}>
          <Badge status="success" text="Healthy" />
        </div>
      </div>

      <Divider />

      <div className="admin-section">
        <div className="section-title">System Settings</div>
        <Row gutter={[16, 16]}>
          <Col xs={24} md={8}>
            <Card className="admin-tile">
              <div className="setting-title">
                <LockOutlined /> Authentication
              </div>
              <div className="setting-row">
                <span>SAML/SSO</span>
                <Switch checked={authSettings.saml} onChange={(value) => setAuthSettings((prev) => ({ ...prev, saml: value }))} />
              </div>
              <div className="setting-row">
                <span>MFA/OTP</span>
                <Switch checked={authSettings.mfa} onChange={(value) => setAuthSettings((prev) => ({ ...prev, mfa: value }))} />
              </div>
              <div className="setting-note">JWT Expiry: 1440 min</div>
            </Card>
          </Col>
          <Col xs={24} md={8}>
            <Card className="admin-tile">
              <div className="setting-title">
                <RadarChartOutlined /> Notifications
              </div>
              <div className="setting-row">
                <span>Email (SMTP)</span>
                <Switch checked={notifications.email} onChange={(value) => setNotifications((prev) => ({ ...prev, email: value }))} />
              </div>
              <div className="setting-row">
                <span>Slack</span>
                <Switch checked={notifications.slack} onChange={(value) => setNotifications((prev) => ({ ...prev, slack: value }))} />
              </div>
              <div className="setting-row">
                <span>ServiceNow</span>
                <Switch checked={notifications.servicenow} onChange={(value) => setNotifications((prev) => ({ ...prev, servicenow: value }))} />
              </div>
            </Card>
          </Col>
          <Col xs={24} md={8}>
            <Card className="admin-tile">
              <div className="setting-title">
                <ThunderboltOutlined /> Feature Flags
              </div>
              <div className="setting-row">
                <span>Watchlists</span>
                <Switch checked={features.watchlist} onChange={(value) => setFeatures((prev) => ({ ...prev, watchlist: value }))} />
              </div>
              <div className="setting-row">
                <span>Debug Mode</span>
                <Switch checked={features.debug} onChange={(value) => setFeatures((prev) => ({ ...prev, debug: value }))} />
              </div>
              <div className="setting-note">Version: 0.1.0</div>
            </Card>
          </Col>
        </Row>
      </div>

      <Divider />

      <div className="admin-section">
        <div className="section-title">Data Retention Policies</div>
        <Row gutter={[16, 16]}>{retentionCards}</Row>
        <div className="setting-note" style={{ marginTop: 12 }}>
          Click any value to edit retention policy.
        </div>
      </div>
    </div>
  );
}
