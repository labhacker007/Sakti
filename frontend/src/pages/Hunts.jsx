import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  Alert,
  Button,
  Card,
  Drawer,
  Select,
  Space,
  Table,
  Tag,
  Typography,
  message
} from "antd";
import { CopyOutlined, ReloadOutlined, RocketOutlined } from "@ant-design/icons";

import {
  executeHunt,
  generateHunt,
  getArticlesReadyForHunting,
  huntStats,
  listHuntExecutions,
  listHunts,
  previewHuntQuery
} from "../api/hunts";

const { Text } = Typography;

const PLATFORM_OPTIONS = [
  { value: "defender", label: "Defender (KQL)" },
  { value: "sentinel", label: "Sentinel (KQL)" },
  { value: "splunk", label: "Splunk (SPL)" },
  { value: "xsiam", label: "XSIAM (XQL)" },
  { value: "wiz", label: "Wiz (WQL)" }
];

export default function Hunts() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Workbench
  const [readyArticles, setReadyArticles] = useState([]);
  const [selectedArticleId, setSelectedArticleId] = useState(null);
  const [platform, setPlatform] = useState("defender");
  const [queryPreview, setQueryPreview] = useState(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [generateLoading, setGenerateLoading] = useState(false);

  // Hunts list
  const [hunts, setHunts] = useState([]);
  const [huntsTotal, setHuntsTotal] = useState(0);
  const [huntPage, setHuntPage] = useState(1);
  const [huntPageSize, setHuntPageSize] = useState(20);
  const [huntFilters, setHuntFilters] = useState({ platform: null, status: null });

  // Hunt detail drawer
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [selectedHunt, setSelectedHunt] = useState(null);
  const [executions, setExecutions] = useState([]);
  const [execLoading, setExecLoading] = useState(false);

  const loadStats = useCallback(async () => {
    const data = await huntStats();
    setStats(data);
  }, []);

  const loadReady = useCallback(async () => {
    const data = await getArticlesReadyForHunting({ limit: 50, offset: 0 });
    setReadyArticles(data.items || []);
  }, []);

  const loadHunts = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const offset = (huntPage - 1) * huntPageSize;
      const params = {
        limit: huntPageSize,
        offset,
        platform: huntFilters.platform || undefined,
        status: huntFilters.status || undefined
      };
      const data = await listHunts(params);
      setHunts(data.items || []);
      setHuntsTotal(data.total || 0);
    } catch (e) {
      setError(e?.response?.data?.detail || "Failed to load hunts");
    } finally {
      setLoading(false);
    }
  }, [huntPage, huntPageSize, huntFilters]);

  const openHunt = useCallback(async (hunt) => {
    setSelectedHunt(hunt);
    setDrawerOpen(true);
    setExecLoading(true);
    try {
      const data = await listHuntExecutions(hunt.id, { limit: 50, offset: 0 });
      setExecutions(data.items || []);
    } finally {
      setExecLoading(false);
    }
  }, []);

  useEffect(() => {
    loadStats();
    loadReady();
  }, [loadStats, loadReady]);

  useEffect(() => {
    loadHunts();
  }, [loadHunts]);

  const tiles = useMemo(() => {
    if (!stats) return [];
    const huntsByStatus = stats.hunts_by_status || {};
    const execByStatus = stats.executions_by_status || {};
    return [
      { key: "total", label: "Total Hunts", value: stats.total_hunts || 0 },
      { key: "not_run", label: "Not Run", value: huntsByStatus.NOT_RUN || 0 },
      { key: "completed", label: "Completed", value: execByStatus.COMPLETED || 0 },
      { key: "failed", label: "Failed", value: execByStatus.FAILED || 0 }
    ];
  }, [stats]);

  const huntColumns = [
    { title: "ID", dataIndex: "id", width: 70, render: (v) => <Tag>#{v}</Tag> },
    {
      title: "Platform",
      dataIndex: "platform",
      width: 120,
      render: (v) => <Tag color="blue">{String(v).toUpperCase()}</Tag>
    },
    { title: "Status", dataIndex: "status", width: 120, render: (v) => <Tag>{v}</Tag> },
    { title: "Title", dataIndex: "title" },
    {
      title: "Actions",
      width: 180,
      render: (_, r) => (
        <Space>
          <Button size="small" onClick={() => openHunt(r)}>
            View
          </Button>
          <Button
            size="small"
            icon={<RocketOutlined />}
            onClick={async () => {
              try {
                const exec = await executeHunt(r.id);
                message.success(`Execution: ${exec.status}`);
                await Promise.all([loadStats(), loadHunts()]);
                if (selectedHunt?.id === r.id) {
                  const data = await listHuntExecutions(r.id, { limit: 50, offset: 0 });
                  setExecutions(data.items || []);
                }
              } catch (e) {
                message.error(e?.response?.data?.detail || "Execute failed");
              }
            }}
          >
            Run
          </Button>
          <Button
            size="small"
            icon={<CopyOutlined />}
            onClick={async () => {
              try {
                await navigator.clipboard.writeText(r.query_logic || "");
                message.success("Query copied");
              } catch {
                message.error("Copy failed");
              }
            }}
          />
        </Space>
      )
    }
  ];

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>Threat Hunts</h1>
          <div className="page-subtitle">Generate and execute hunts across connected platforms.</div>
        </div>
        <Space>
          <Button
            icon={<ReloadOutlined />}
            onClick={async () => {
              await Promise.all([loadStats(), loadReady(), loadHunts()]);
            }}
          >
            Refresh
          </Button>
        </Space>
      </div>

      {error ? (
        <Alert type="error" showIcon message="Failed to load" description={error} style={{ marginBottom: 12 }} />
      ) : null}

      <div className="tile-row">
        {tiles.map((t) => (
          <Card key={t.key} className="tile" hoverable>
            <div className="tile-label">{t.label}</div>
            <div className="tile-value">{t.value}</div>
          </Card>
        ))}
      </div>

      <div className="panel" style={{ marginTop: 12 }}>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
          <Card
            title="Articles Pending Hunt"
            extra={<Tag>{readyArticles.length}</Tag>}
            styles={{ body: { paddingTop: 8 } }}
          >
            <Select
              showSearch
              placeholder="Choose an article..."
              style={{ width: "100%" }}
              value={selectedArticleId}
              onChange={(v) => setSelectedArticleId(v)}
              options={readyArticles.map((a) => ({ value: a.id, label: `#${a.id} - ${a.title}` }))}
              filterOption={(input, opt) => (opt?.label || "").toLowerCase().includes(input.toLowerCase())}
            />
          </Card>

          <Card title="Generate Query" styles={{ body: { paddingTop: 8 } }}>
            <Space wrap style={{ marginBottom: 10 }}>
              <Select value={platform} onChange={setPlatform} options={PLATFORM_OPTIONS} style={{ width: 220 }} />
              <Button
                loading={previewLoading}
                disabled={!selectedArticleId}
                onClick={async () => {
                  if (!selectedArticleId) return;
                  setPreviewLoading(true);
                  try {
                    const data = await previewHuntQuery(selectedArticleId, platform);
                    setQueryPreview(data);
                  } catch (e) {
                    message.error(e?.response?.data?.detail || "Preview failed");
                  } finally {
                    setPreviewLoading(false);
                  }
                }}
              >
                Preview
              </Button>
              <Button
                type="primary"
                icon={<RocketOutlined />}
                loading={generateLoading}
                disabled={!selectedArticleId}
                onClick={async () => {
                  if (!selectedArticleId) return;
                  setGenerateLoading(true);
                  try {
                    const hunt = await generateHunt(selectedArticleId, platform);
                    message.success(`Generated hunt #${hunt.id}`);
                    await Promise.all([loadHunts(), loadStats()]);
                  } catch (e) {
                    message.error(e?.response?.data?.detail || "Generate failed");
                  } finally {
                    setGenerateLoading(false);
                  }
                }}
              >
                Generate
              </Button>
            </Space>
            {queryPreview?.query_logic ? (
              <pre className="mono" style={{ whiteSpace: "pre-wrap", margin: 0 }}>
                {queryPreview.query_logic}
              </pre>
            ) : (
              <Text type="secondary">Pick an article and preview a platform query.</Text>
            )}
          </Card>
        </div>
      </div>

      <div className="panel" style={{ marginTop: 12 }}>
        <div className="table-toolbar" style={{ gap: 12, flexWrap: "wrap" }}>
          <Space wrap>
            <Select
              placeholder="Platform"
              allowClear
              value={huntFilters.platform}
              onChange={(v) => {
                setHuntPage(1);
                setHuntFilters((prev) => ({ ...prev, platform: v || null }));
              }}
              options={PLATFORM_OPTIONS.map((p) => ({ value: p.value, label: p.label }))}
              style={{ width: 220 }}
            />
            <Select
              placeholder="Status"
              allowClear
              value={huntFilters.status}
              onChange={(v) => {
                setHuntPage(1);
                setHuntFilters((prev) => ({ ...prev, status: v || null }));
              }}
              options={[
                { value: "NOT_RUN", label: "NOT_RUN" },
                { value: "RUNNING", label: "RUNNING" },
                { value: "COMPLETED", label: "COMPLETED" },
                { value: "FAILED", label: "FAILED" },
                { value: "PARTIAL", label: "PARTIAL" }
              ]}
              style={{ width: 180 }}
            />
          </Space>
        </div>

        <Table
          rowKey="id"
          columns={huntColumns}
          dataSource={hunts}
          loading={loading}
          pagination={{
            current: huntPage,
            pageSize: huntPageSize,
            total: huntsTotal,
            showSizeChanger: true,
            onChange: (p, ps) => {
              setHuntPage(p);
              setHuntPageSize(ps);
            }
          }}
        />
      </div>

      <Drawer
        open={drawerOpen}
        onClose={() => {
          setDrawerOpen(false);
          setSelectedHunt(null);
          setExecutions([]);
        }}
        width={720}
        placement="right"
        title={
          <Space>
            <Text strong>{selectedHunt ? `Hunt #${selectedHunt.id}` : "Hunt"}</Text>
            {selectedHunt?.platform ? <Tag color="blue">{String(selectedHunt.platform).toUpperCase()}</Tag> : null}
            {selectedHunt?.status ? <Tag>{selectedHunt.status}</Tag> : null}
          </Space>
        }
      >
        {!selectedHunt ? null : (
          <>
            <Space style={{ justifyContent: "space-between", width: "100%", marginBottom: 10 }}>
              <Text type="secondary">{selectedHunt.title}</Text>
              <Space>
                <Button
                  icon={<CopyOutlined />}
                  onClick={async () => {
                    try {
                      await navigator.clipboard.writeText(selectedHunt.query_logic || "");
                      message.success("Query copied");
                    } catch {
                      message.error("Copy failed");
                    }
                  }}
                >
                  Copy Query
                </Button>
                <Button
                  type="primary"
                  icon={<RocketOutlined />}
                  onClick={async () => {
                    try {
                      const exec = await executeHunt(selectedHunt.id);
                      message.success(`Execution: ${exec.status}`);
                      const data = await listHuntExecutions(selectedHunt.id, { limit: 50, offset: 0 });
                      setExecutions(data.items || []);
                      await Promise.all([loadStats(), loadHunts()]);
                    } catch (e) {
                      message.error(e?.response?.data?.detail || "Execute failed");
                    }
                  }}
                >
                  Run Hunt
                </Button>
              </Space>
            </Space>

            <Card size="small" style={{ marginBottom: 12 }}>
              <pre className="mono" style={{ whiteSpace: "pre-wrap", margin: 0 }}>
                {selectedHunt.query_logic}
              </pre>
            </Card>

            <Text strong>Execution History</Text>
            <Table
              style={{ marginTop: 8 }}
              size="small"
              rowKey="id"
              loading={execLoading}
              dataSource={executions}
              pagination={false}
              columns={[
                { title: "Exec", dataIndex: "id", width: 80, render: (v) => <Tag>#{v}</Tag> },
                { title: "Status", dataIndex: "status", width: 120, render: (v) => <Tag>{v}</Tag> },
                { title: "Hits", dataIndex: "hits_count", width: 80, render: (v) => (v === null || v === undefined ? "-" : v) },
                { title: "Time", dataIndex: "execution_time_ms", width: 90, render: (v) => (v ? `${v}ms` : "-") },
                { title: "Summary", dataIndex: "findings_summary", ellipsis: true }
              ]}
            />
          </>
        )}
      </Drawer>
    </div>
  );
}

