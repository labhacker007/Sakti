import React, { useCallback, useEffect, useMemo, useState } from "react";
import { Alert, Button, Card, Col, Row, Select, Space, Table, Tag, Typography } from "antd";
import { ReloadOutlined } from "@ant-design/icons";
import { useNavigate } from "react-router-dom";

import { fetchAnalyticsDashboard } from "../api/analytics";
import { fetchArticles } from "../api/articles";
import { listConnectors } from "../api/connectors";

const { Text } = Typography;

const TIME_RANGES = [
  { value: "24h", label: "Last 24h" },
  { value: "7d", label: "Last 7 days" },
  { value: "30d", label: "Last 30 days" },
  { value: "90d", label: "Last 90 days" },
  { value: "all", label: "All time" }
];

const startDateForRange = (range) => {
  const now = new Date();
  const ms = {
    "24h": 24 * 60 * 60 * 1000,
    "7d": 7 * 24 * 60 * 60 * 1000,
    "30d": 30 * 24 * 60 * 60 * 1000,
    "90d": 90 * 24 * 60 * 60 * 1000
  }[range];
  if (!ms) return null;
  return new Date(now.getTime() - ms);
};

export default function Dashboard() {
  const navigate = useNavigate();

  const [timeRange, setTimeRange] = useState("7d");
  const [metrics, setMetrics] = useState(null);
  const [connectors, setConnectors] = useState([]);
  const [recent, setRecent] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const start = startDateForRange(timeRange);
      const params = start ? { start_date: start.toISOString() } : {};
      const [m, c, a] = await Promise.all([
        fetchAnalyticsDashboard(params),
        listConnectors({ include_inactive: true, limit: 50, offset: 0 }),
        fetchArticles({ limit: 8, offset: 0 })
      ]);
      setMetrics(m);
      setConnectors(c.items || []);
      setRecent(a.items || []);
    } catch (e) {
      setError(e?.response?.data?.detail || "Failed to load dashboard");
    } finally {
      setLoading(false);
    }
  }, [timeRange]);

  useEffect(() => {
    load();
  }, [load]);

  const tiles = useMemo(() => {
    const s = metrics?.summary || {};
    return [
      { key: "total", label: "Total Articles", value: s.total_articles || 0, onClick: () => navigate("/articles") },
      { key: "pending", label: "Pending", value: s.articles_pending || 0, onClick: () => navigate("/articles") },
      { key: "high", label: "High Priority", value: s.high_priority || 0, onClick: () => navigate("/articles?high_priority=true") },
      { key: "iocs", label: "IOCs", value: s.iocs_extracted || 0, onClick: () => navigate("/intelligence") },
      { key: "ttps", label: "TTPs", value: s.ttps_mapped || 0, onClick: () => navigate("/intelligence") },
      { key: "hunts", label: "Hunts", value: s.hunts_total || 0, onClick: () => navigate("/hunts") },
      { key: "hOk", label: "Hunts Completed", value: s.hunts_completed || 0, onClick: () => navigate("/hunts") },
      { key: "hFail", label: "Hunts Failed", value: s.hunts_failed || 0, onClick: () => navigate("/hunts") }
    ];
  }, [metrics, navigate]);

  const connectorSummary = useMemo(() => {
    const active = connectors.filter((c) => c.is_active);
    const ok = active.filter((c) => c.last_test_status === "CONNECTED").length;
    const err = active.filter((c) => c.last_test_status === "ERROR").length;
    return { active: active.length, ok, err };
  }, [connectors]);

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>Operations Dashboard</h1>
          <div className="page-subtitle">Real-time overview of ingestion, intelligence, hunts, and platform health.</div>
        </div>
        <Space>
          <Select value={timeRange} onChange={setTimeRange} options={TIME_RANGES} style={{ width: 160 }} />
          <Button icon={<ReloadOutlined />} loading={loading} onClick={load}>
            Refresh
          </Button>
        </Space>
      </div>

      {error ? (
        <Alert type="error" showIcon message="Failed to load" description={error} style={{ marginBottom: 12 }} />
      ) : null}

      <Row gutter={[12, 12]}>
        {tiles.map((t) => (
          <Col key={t.key} xs={12} md={6} lg={3}>
            <Card className="tile" hoverable onClick={t.onClick}>
              <div className="tile-label">{t.label}</div>
              <div className="tile-value">{t.value}</div>
            </Card>
          </Col>
        ))}
      </Row>

      <Row gutter={[12, 12]} style={{ marginTop: 12 }}>
        <Col xs={24} lg={12}>
          <Card title="Connector Status" extra={<Tag>{connectorSummary.active} active</Tag>}>
            <Space style={{ marginBottom: 8 }}>
              <Tag color={connectorSummary.err > 0 ? "red" : "green"}>
                {connectorSummary.err > 0 ? `${connectorSummary.err} errors` : `${connectorSummary.ok} connected`}
              </Tag>
              <Text type="secondary">Configure and test connectors in Admin.</Text>
            </Space>
            <Table
              size="small"
              rowKey="id"
              pagination={false}
              dataSource={connectors}
              columns={[
                { title: "Name", dataIndex: "name" },
                { title: "Type", dataIndex: "connector_type", width: 140, render: (v) => <Tag>{v}</Tag> },
                {
                  title: "Status",
                  width: 140,
                  render: (_, r) =>
                    !r.is_active ? (
                      <Tag>DISABLED</Tag>
                    ) : (
                      <Tag color={r.last_test_status === "CONNECTED" ? "green" : r.last_test_status === "ERROR" ? "red" : "gold"}>
                        {r.last_test_status || "UNKNOWN"}
                      </Tag>
                    )
                }
              ]}
            />
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card title="Recent Articles" extra={<Button size="small" onClick={() => navigate("/articles")}>Open Queue</Button>}>
            <Table
              size="small"
              rowKey="id"
              pagination={false}
              dataSource={recent}
              columns={[
                {
                  title: "Title",
                  dataIndex: "title",
                  render: (v, r) => (
                    <Space direction="vertical" size={0}>
                      <Text strong={!r.is_read}>{v}</Text>
                      <Text type="secondary" style={{ fontSize: 12 }}>
                        #{r.id} • {r.status} • {r.is_high_priority ? "Priority" : "Normal"}
                      </Text>
                    </Space>
                  )
                }
              ]}
              onRow={(record) => ({
                onClick: () => navigate(`/articles`)
              })}
            />
          </Card>
        </Col>
      </Row>
    </div>
  );
}
