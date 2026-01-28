import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  Alert,
  Badge,
  Button,
  Card,
  Drawer,
  Input,
  Modal,
  Select,
  Space,
  Switch,
  Table,
  Tabs,
  Tag,
  Typography,
  message
} from "antd";
import {
  CopyOutlined,
  ReloadOutlined,
  RocketOutlined,
  SearchOutlined,
  StarOutlined
} from "@ant-design/icons";
import { useLocation } from "react-router-dom";

import {
  addComment,
  batchDeleteArticles,
  batchUpdateStatus,
  deleteComment,
  extractIntelligence,
  fetchArticle,
  fetchArticles,
  fetchArticleStats,
  fetchComments,
  markRead,
  summarizeArticle,
  updateArticleAnalysis,
  updateArticleStatus,
  updateComment
} from "../api/articles";
import { fetchSources, fetchSourceStats } from "../api/sources";
import { fetchIntelligence } from "../api/intelligence";
import {
  executeHunt,
  generateHunt,
  listHuntExecutions,
  listHunts,
  previewHuntQuery
} from "../api/hunts";
import { useAuthStore } from "../store/auth";

const { Text, Title } = Typography;

const STATUS_LABELS = {
  NEW: "New",
  IN_ANALYSIS: "In Analysis",
  NEED_TO_HUNT: "Need to Hunt",
  HUNT_GENERATED: "Hunt Generated",
  REVIEWED: "Reviewed",
  ARCHIVED: "Archived"
};

const STATUS_COLORS = {
  NEW: "blue",
  IN_ANALYSIS: "gold",
  NEED_TO_HUNT: "orange",
  HUNT_GENERATED: "cyan",
  REVIEWED: "green",
  ARCHIVED: "default"
};

const SLA_THRESHOLDS_HOURS = {
  NEW: 4,
  IN_ANALYSIS: 24,
  NEED_TO_HUNT: 8
};

const sanitizeHtml = (html) => {
  if (!html) return "";
  // Minimal safety: remove scripts/iframes/styles and inline event handlers.
  return String(html)
    .replace(/<\s*(script|style|iframe)[^>]*>[\s\S]*?<\s*[\/]\s*\1\s*>/gi, "")
    .replace(/\son\w+\s*=\s*(['"]).*?\1/gi, "")
    .replace(/javascript:/gi, "");
};

export default function Articles() {
  const location = useLocation();
  const { isAdmin, permissions } = useAuthStore();

  const [stats, setStats] = useState(null);
  const [articles, setArticles] = useState([]);
  const [total, setTotal] = useState(0);
  const [sources, setSources] = useState([]);
  const [sourceStats, setSourceStats] = useState([]);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const [filters, setFilters] = useState({
    status: null,
    source_id: null,
    high_priority_only: false,
    sla_breached: false,
    unread_only: false,
    search: ""
  });
  const [activeTile, setActiveTile] = useState("TOTAL");

  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);

  const [selectedRowKeys, setSelectedRowKeys] = useState([]);
  const [bulkStatus, setBulkStatus] = useState(null);
  const [bulkLoading, setBulkLoading] = useState(false);

  const [sourceDrawerOpen, setSourceDrawerOpen] = useState(false);

  // Detail drawer
  const [detailOpen, setDetailOpen] = useState(false);
  const [detailTab, setDetailTab] = useState("summary");
  const [selectedArticleId, setSelectedArticleId] = useState(null);
  const [selectedArticle, setSelectedArticle] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);

  // Comments
  const [comments, setComments] = useState([]);
  const [commentText, setCommentText] = useState("");
  const [commentsLoading, setCommentsLoading] = useState(false);
  const [editingComment, setEditingComment] = useState(null);
  const [editingText, setEditingText] = useState("");

  // Intelligence
  const [intelItems, setIntelItems] = useState([]);
  const [intelLoading, setIntelLoading] = useState(false);

  // Hunts
  const [hunts, setHunts] = useState([]);
  const [huntsLoading, setHuntsLoading] = useState(false);
  const [platform, setPlatform] = useState("defender");
  const [queryPreview, setQueryPreview] = useState(null);
  const [queryPreviewLoading, setQueryPreviewLoading] = useState(false);
  const [executions, setExecutions] = useState([]);
  const [executionsLoading, setExecutionsLoading] = useState(false);

  const can = useCallback(
    (perm) => {
      if (isAdmin) return true;
      const apiPerms = permissions?.api_permissions || [];
      return apiPerms.includes(perm) || apiPerms.includes("*");
    },
    [isAdmin, permissions]
  );

  const loadStats = useCallback(async () => {
    const data = await fetchArticleStats();
    setStats(data);
  }, []);

  const loadSources = useCallback(async () => {
    const [sourceData, statsData] = await Promise.all([fetchSources(), fetchSourceStats()]);
    setSources(sourceData);
    setSourceStats(statsData);
  }, []);

  const loadArticles = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const offset = (page - 1) * pageSize;
      const data = await fetchArticles({
        status: filters.status || undefined,
        source_id: filters.source_id || undefined,
        high_priority_only: filters.high_priority_only || undefined,
        sla_breached: filters.sla_breached || undefined,
        unread_only: filters.unread_only || undefined,
        search: filters.search || undefined,
        limit: pageSize,
        offset
      });
      setArticles(data.items || []);
      setTotal(data.total || 0);
    } catch (e) {
      setError(e?.response?.data?.detail || "Failed to load articles");
    } finally {
      setLoading(false);
    }
  }, [filters, page, pageSize]);

  const openArticle = useCallback(async (articleId) => {
    setSelectedArticleId(articleId);
    setDetailOpen(true);
    setDetailLoading(true);
    try {
      const data = await fetchArticle(articleId);
      setSelectedArticle(data);
    } catch (e) {
      message.error(e?.response?.data?.detail || "Failed to load article");
    } finally {
      setDetailLoading(false);
    }
  }, []);

  const refreshDetail = useCallback(async () => {
    if (!selectedArticleId) return;
    const data = await fetchArticle(selectedArticleId);
    setSelectedArticle(data);
  }, [selectedArticleId]);

  const loadComments = useCallback(async () => {
    if (!selectedArticleId) return;
    setCommentsLoading(true);
    try {
      const data = await fetchComments(selectedArticleId);
      setComments(data || []);
    } finally {
      setCommentsLoading(false);
    }
  }, [selectedArticleId]);

  const loadIntelligence = useCallback(async () => {
    if (!selectedArticleId) return;
    setIntelLoading(true);
    try {
      const data = await fetchIntelligence({ article_id: selectedArticleId, limit: 200, offset: 0 });
      setIntelItems(data.items || []);
    } finally {
      setIntelLoading(false);
    }
  }, [selectedArticleId]);

  const loadHunts = useCallback(async () => {
    if (!selectedArticleId) return;
    setHuntsLoading(true);
    try {
      const data = await listHunts({ article_id: selectedArticleId, limit: 50, offset: 0 });
      setHunts(data.items || []);
    } finally {
      setHuntsLoading(false);
    }
  }, [selectedArticleId]);

  const loadExecutions = useCallback(async () => {
    if (!hunts?.length) {
      setExecutions([]);
      return;
    }
    setExecutionsLoading(true);
    try {
      const newest = hunts[0];
      const data = await listHuntExecutions(newest.id, { limit: 50, offset: 0 });
      setExecutions(data.items || []);
    } finally {
      setExecutionsLoading(false);
    }
  }, [hunts]);

  useEffect(() => {
    loadStats();
    loadSources();
  }, [loadStats, loadSources]);

  useEffect(() => {
    const params = new URLSearchParams(location.search || "");
    const status = params.get("status");
    const high = params.get("high_priority");
    const unread = params.get("unread");
    const sourceId = params.get("source_id");
    const sla = params.get("sla_breached");
    const articleId = params.get("article_id");
    if (articleId) {
      const parsed = Number(articleId);
      if (!Number.isNaN(parsed) && parsed > 0) {
        openArticle(parsed);
      }
    }

    if (status || high || unread || sourceId || sla) {
      setPage(1);
      setFilters((prev) => ({
        ...prev,
        status: status || prev.status,
        high_priority_only: high === "true" ? true : prev.high_priority_only,
        unread_only: unread === "true" ? true : prev.unread_only,
        source_id: sourceId ? Number(sourceId) : prev.source_id,
        sla_breached: sla === "true" ? true : prev.sla_breached
      }));
    }
  }, [location.search, openArticle]);

  useEffect(() => {
    loadArticles();
  }, [loadArticles]);

  useEffect(() => {
    if (!detailOpen) return;
    loadComments();
    loadIntelligence();
    loadHunts();
  }, [detailOpen, loadComments, loadIntelligence, loadHunts]);

  useEffect(() => {
    if (!detailOpen) return;
    loadExecutions();
  }, [detailOpen, loadExecutions]);

  const tiles = useMemo(() => {
    if (!stats) return [];
    return [
      { key: "TOTAL", label: "Total", value: stats.total },
      { key: "NEW", label: "New", value: stats.status_counts.NEW || 0 },
      { key: "IN_ANALYSIS", label: "In Analysis", value: stats.status_counts.IN_ANALYSIS || 0 },
      { key: "NEED_TO_HUNT", label: "Need to Hunt", value: stats.status_counts.NEED_TO_HUNT || 0 },
      { key: "HUNT_GENERATED", label: "Hunts Generated", value: stats.status_counts.HUNT_GENERATED || 0 },
      { key: "REVIEWED", label: "Reviewed", value: stats.status_counts.REVIEWED || 0 },
      { key: "HIGH_PRIORITY", label: "High Priority", value: stats.high_priority },
      { key: "SLA", label: "SLA Breaches", value: stats.sla_breaches },
      { key: "SOURCES", label: "Sources", value: stats.sources },
      { key: "ARCHIVED", label: "Archived", value: stats.status_counts.ARCHIVED || 0 }
    ];
  }, [stats]);

  const applyTile = (tileKey) => {
    setActiveTile(tileKey);
    setPage(1);
    if (tileKey === "TOTAL") {
      setFilters((prev) => ({
        ...prev,
        status: null,
        source_id: null,
        high_priority_only: false,
        sla_breached: false
      }));
      return;
    }
    if (tileKey === "HIGH_PRIORITY") {
      setFilters((prev) => ({
        ...prev,
        status: null,
        source_id: null,
        high_priority_only: true,
        sla_breached: false
      }));
      return;
    }
    if (tileKey === "SLA") {
      setFilters((prev) => ({
        ...prev,
        status: null,
        source_id: null,
        high_priority_only: false,
        sla_breached: true
      }));
      return;
    }
    if (tileKey === "SOURCES") {
      setSourceDrawerOpen(true);
      return;
    }
    if (STATUS_LABELS[tileKey]) {
      setFilters((prev) => ({
        ...prev,
        status: tileKey,
        source_id: null,
        high_priority_only: false,
        sla_breached: false
      }));
    }
  };

  const sourceOptions = useMemo(
    () => sources.map((source) => ({ label: source.name, value: source.id })),
    [sources]
  );

  const statusOptions = useMemo(
    () => Object.entries(STATUS_LABELS).map(([value, label]) => ({ label, value })),
    []
  );

  const columns = [
    {
      title: "",
      dataIndex: "is_read",
      width: 26,
      render: (isRead) => (isRead ? null : <Badge status="processing" />)
    },
    {
      title: "Title",
      dataIndex: "title",
      key: "title",
      render: (text, record) => (
        <Space size={8}>
          {record.is_high_priority ? (
            <Tag color="orange" icon={<StarOutlined />}>
              Priority
            </Tag>
          ) : null}
          <Text strong={!record.is_read}>{text}</Text>
        </Space>
      )
    },
    {
      title: "Source",
      dataIndex: "source_id",
      key: "source",
      width: 180,
      render: (sourceId) => sources.find((s) => s.id === sourceId)?.name || "Unknown"
    },
    {
      title: "Status",
      dataIndex: "status",
      key: "status",
      width: 160,
      render: (value, record) => {
        const ageHours = record.created_at ? (Date.now() - new Date(record.created_at)) / (1000 * 60 * 60) : 0;
        const threshold = SLA_THRESHOLDS_HOURS[value];
        const breaching = threshold ? ageHours > threshold : false;
        return (
          <Space size={8}>
            <Tag color={STATUS_COLORS[value] || "default"}>{STATUS_LABELS[value] || value}</Tag>
            {breaching ? <Tag color="red">SLA</Tag> : null}
          </Space>
        );
      }
    },
    {
      title: "Published",
      dataIndex: "published_at",
      key: "published",
      width: 190,
      render: (value) => (value ? new Date(value).toLocaleString() : "-")
    },
    {
      title: "Actions",
      key: "actions",
      width: 120,
      render: (_, record) => (
        <Space>
          <Button size="small" onClick={() => openArticle(record.id)}>
            View
          </Button>
        </Space>
      )
    }
  ];

  const bulkMenu = (
    <Space wrap>
      <Select
        placeholder="Bulk status"
        value={bulkStatus}
        onChange={setBulkStatus}
        options={statusOptions}
        style={{ width: 200 }}
      />
      <Button
        disabled={!bulkStatus || selectedRowKeys.length === 0}
        loading={bulkLoading}
        onClick={async () => {
          setBulkLoading(true);
          try {
            await batchUpdateStatus(selectedRowKeys, bulkStatus);
            message.success(`Updated ${selectedRowKeys.length} articles`);
            setSelectedRowKeys([]);
            setBulkStatus(null);
            await Promise.all([loadStats(), loadArticles()]);
          } catch (e) {
            message.error(e?.response?.data?.detail || "Bulk update failed");
          } finally {
            setBulkLoading(false);
          }
        }}
      >
        Apply
      </Button>
      <Button
        danger
        disabled={!isAdmin || selectedRowKeys.length === 0}
        onClick={() => {
          Modal.confirm({
            title: "Delete selected articles?",
            content: "This will permanently delete the selected articles.",
            okText: "Delete",
            okButtonProps: { danger: true },
            onOk: async () => {
              setBulkLoading(true);
              try {
                await batchDeleteArticles(selectedRowKeys);
                message.success(`Deleted ${selectedRowKeys.length} articles`);
                setSelectedRowKeys([]);
                await Promise.all([loadStats(), loadArticles()]);
              } catch (e) {
                message.error(e?.response?.data?.detail || "Delete failed");
              } finally {
                setBulkLoading(false);
              }
            }
          });
        }}
      >
        Delete
      </Button>
    </Space>
  );

  const summaryTab = (
    <div style={{ paddingTop: 8 }}>
      {!selectedArticle ? (
        <Alert type="info" showIcon message="Select an article to view details." />
      ) : (
        <>
          <Space wrap style={{ marginBottom: 12 }}>
            <Select
              value={selectedArticle.status}
              options={statusOptions}
              style={{ width: 220 }}
              onChange={async (value) => {
                try {
                  await updateArticleStatus(selectedArticle.id, value);
                  message.success("Status updated");
                  await Promise.all([refreshDetail(), loadStats(), loadArticles()]);
                } catch (e) {
                  message.error(e?.response?.data?.detail || "Status update failed");
                }
              }}
            />
            <Switch
              checked={!selectedArticle.is_read}
              checkedChildren="Unread"
              unCheckedChildren="Read"
              onChange={async (unread) => {
                try {
                  await markRead(selectedArticle.id, !unread);
                  await Promise.all([refreshDetail(), loadArticles()]);
                } catch {
                  message.error("Failed to update read status");
                }
              }}
            />
            <Button
              loading={detailLoading}
              icon={<ReloadOutlined />}
              onClick={async () => {
                await Promise.all([refreshDetail(), loadComments(), loadIntelligence(), loadHunts()]);
              }}
            >
              Refresh
            </Button>
            <Button
              type="primary"
              disabled={!can("analyze:articles")}
              onClick={async () => {
                try {
                  await summarizeArticle(selectedArticle.id);
                  message.success("Summaries generated");
                  await refreshDetail();
                } catch (e) {
                  message.error(e?.response?.data?.detail || "Summarize failed");
                }
              }}
            >
              Generate Summaries
            </Button>
            <Button
              disabled={!can("extract:intelligence")}
              onClick={async () => {
                try {
                  await extractIntelligence(selectedArticle.id);
                  message.success("Extraction completed");
                  await loadIntelligence();
                } catch (e) {
                  message.error(e?.response?.data?.detail || "Extraction failed");
                }
              }}
            >
              Extract IOCs/TTPs
            </Button>
          </Space>

          <Card size="small" style={{ marginBottom: 12 }}>
            <Title level={5} style={{ marginTop: 0 }}>
              Executive Summary
            </Title>
            <Input.TextArea
              value={selectedArticle.executive_summary || ""}
              onChange={(e) =>
                setSelectedArticle((prev) => ({ ...prev, executive_summary: e.target.value }))
              }
              autoSize={{ minRows: 4, maxRows: 12 }}
              placeholder="Generate or write executive summary..."
            />
            <div style={{ marginTop: 10, display: "flex", justifyContent: "flex-end" }}>
              <Button
                type="primary"
                disabled={!can("analyze:articles")}
                onClick={async () => {
                  try {
                    await updateArticleAnalysis(selectedArticle.id, {
                      executive_summary: selectedArticle.executive_summary || ""
                    });
                    message.success("Saved");
                  } catch (e) {
                    message.error(e?.response?.data?.detail || "Save failed");
                  }
                }}
              >
                Save
              </Button>
            </div>
          </Card>

          <Card size="small">
            <Title level={5} style={{ marginTop: 0 }}>
              Technical Summary
            </Title>
            <Input.TextArea
              value={selectedArticle.technical_summary || ""}
              onChange={(e) =>
                setSelectedArticle((prev) => ({ ...prev, technical_summary: e.target.value }))
              }
              autoSize={{ minRows: 6, maxRows: 16 }}
              placeholder="Generate or write technical summary..."
            />
            <div style={{ marginTop: 10, display: "flex", justifyContent: "flex-end" }}>
              <Button
                type="primary"
                disabled={!can("analyze:articles")}
                onClick={async () => {
                  try {
                    await updateArticleAnalysis(selectedArticle.id, {
                      technical_summary: selectedArticle.technical_summary || ""
                    });
                    message.success("Saved");
                  } catch (e) {
                    message.error(e?.response?.data?.detail || "Save failed");
                  }
                }}
              >
                Save
              </Button>
            </div>
          </Card>
        </>
      )}
    </div>
  );

  const rawTab = (
    <div style={{ paddingTop: 8 }}>
      {!selectedArticle ? (
        <Alert type="info" showIcon message="Select an article to view raw content." />
      ) : (
        <>
          {selectedArticle.url ? (
            <Alert
              type="info"
              showIcon
              message="Original source"
              description={
                <a href={selectedArticle.url} target="_blank" rel="noreferrer">
                  {selectedArticle.url}
                </a>
              }
            />
          ) : null}
          <div style={{ marginTop: 12 }} />
          <Card size="small">
            <div
              style={{ fontSize: 14, lineHeight: 1.55 }}
              dangerouslySetInnerHTML={{
                __html: sanitizeHtml(selectedArticle.normalized_content || selectedArticle.raw_content || "")
              }}
            />
          </Card>
        </>
      )}
    </div>
  );

  const intelligenceTab = (
    <div style={{ paddingTop: 8 }}>
      <Space style={{ marginBottom: 10 }}>
        <Button icon={<ReloadOutlined />} loading={intelLoading} onClick={loadIntelligence}>
          Refresh
        </Button>
      </Space>
      <Table
        rowKey="id"
        size="small"
        loading={intelLoading}
        dataSource={intelItems}
        pagination={false}
        columns={[
          {
            title: "Type",
            dataIndex: "intelligence_type",
            width: 110,
            render: (v) => <Tag>{v}</Tag>
          },
          {
            title: "Value",
            dataIndex: "value",
            render: (v) => (
              <Space>
                <Text className="mono">{v}</Text>
                <Button
                  size="small"
                  icon={<CopyOutlined />}
                  onClick={async () => {
                    try {
                      await navigator.clipboard.writeText(String(v));
                      message.success("Copied");
                    } catch {
                      message.error("Copy failed");
                    }
                  }}
                />
              </Space>
            )
          },
          {
            title: "Conf",
            dataIndex: "confidence",
            width: 90,
            render: (v) => <Tag color={v >= 80 ? "green" : v >= 50 ? "blue" : "orange"}>{v}%</Tag>
          },
          {
            title: "MITRE",
            dataIndex: "mitre_id",
            width: 110,
            render: (v) => (v ? <Tag color="purple">{v}</Tag> : "-")
          },
          {
            title: "Review",
            width: 120,
            render: (_, r) => {
              if (r.is_false_positive) return <Tag color="red">False+</Tag>;
              if (r.is_reviewed) return <Tag color="green">Reviewed</Tag>;
              return <Tag>Pending</Tag>;
            }
          }
        ]}
      />
      {!intelItems.length && !intelLoading ? (
        <div style={{ marginTop: 10 }}>
          <Alert type="info" showIcon message="No intelligence extracted for this article yet." />
        </div>
      ) : null}
    </div>
  );

  const huntsTab = (
    <div style={{ paddingTop: 8 }}>
      <Space wrap style={{ marginBottom: 10 }}>
        <Select
          value={platform}
          onChange={setPlatform}
          options={[
            { value: "defender", label: "Defender (KQL)" },
            { value: "sentinel", label: "Sentinel (KQL)" },
            { value: "splunk", label: "Splunk (SPL)" },
            { value: "xsiam", label: "XSIAM (XQL)" },
            { value: "wiz", label: "Wiz (WQL)" }
          ]}
          style={{ width: 220 }}
        />
        <Button
          icon={<SearchOutlined />}
          loading={queryPreviewLoading}
          disabled={!selectedArticleId}
          onClick={async () => {
            if (!selectedArticleId) return;
            setQueryPreviewLoading(true);
            try {
              const data = await previewHuntQuery(selectedArticleId, platform);
              setQueryPreview(data);
            } catch (e) {
              message.error(e?.response?.data?.detail || "Preview failed");
            } finally {
              setQueryPreviewLoading(false);
            }
          }}
        >
          Preview Query
        </Button>
        <Button
          type="primary"
          icon={<RocketOutlined />}
          disabled={!can("create:hunts") || !selectedArticleId}
          onClick={async () => {
            if (!selectedArticleId) return;
            try {
              const hunt = await generateHunt(selectedArticleId, platform);
              message.success(`Hunt generated (#${hunt.id})`);
              await loadHunts();
            } catch (e) {
              message.error(e?.response?.data?.detail || "Generate failed");
            }
          }}
        >
          Generate Hunt
        </Button>
        <Button icon={<ReloadOutlined />} loading={huntsLoading} onClick={loadHunts}>
          Refresh
        </Button>
      </Space>

      {queryPreview?.query_logic ? (
        <Card size="small" style={{ marginBottom: 12 }}>
          <Space style={{ justifyContent: "space-between", width: "100%" }}>
            <Text strong>Query Preview</Text>
            <Button
              size="small"
              icon={<CopyOutlined />}
              onClick={async () => {
                try {
                  await navigator.clipboard.writeText(queryPreview.query_logic);
                  message.success("Copied");
                } catch {
                  message.error("Copy failed");
                }
              }}
            >
              Copy
            </Button>
          </Space>
          <pre className="mono" style={{ marginTop: 10, whiteSpace: "pre-wrap" }}>
            {queryPreview.query_logic}
          </pre>
        </Card>
      ) : null}

      <Table
        rowKey="id"
        size="small"
        loading={huntsLoading}
        dataSource={hunts}
        pagination={false}
        columns={[
          { title: "ID", dataIndex: "id", width: 70, render: (v) => <Tag>#{v}</Tag> },
          {
            title: "Platform",
            dataIndex: "platform",
            width: 120,
            render: (v) => <Tag color="blue">{String(v).toUpperCase()}</Tag>
          },
          { title: "Status", dataIndex: "status", width: 130, render: (v) => <Tag>{v}</Tag> },
          { title: "Title", dataIndex: "title" },
          {
            title: "Actions",
            width: 170,
            render: (_, r) => (
              <Space>
                <Button
                  size="small"
                  disabled={!can("execute:hunts")}
                  onClick={async () => {
                    try {
                      const exec = await executeHunt(r.id);
                      message.success(`Execution: ${exec.status}`);
                      await Promise.all([loadHunts(), loadExecutions()]);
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
                      await navigator.clipboard.writeText(r.query_logic);
                      message.success("Query copied");
                    } catch {
                      message.error("Copy failed");
                    }
                  }}
                />
              </Space>
            )
          }
        ]}
      />

      <div style={{ marginTop: 12 }}>
        <Text type="secondary">Latest executions (newest hunt)</Text>
      </div>
      <Table
        rowKey="id"
        size="small"
        style={{ marginTop: 8 }}
        loading={executionsLoading}
        dataSource={executions}
        pagination={false}
        columns={[
          { title: "Exec ID", dataIndex: "id", width: 90, render: (v) => <Tag>#{v}</Tag> },
          {
            title: "Status",
            dataIndex: "status",
            width: 120,
            render: (v) => <Tag color={v === "COMPLETED" ? "green" : v === "FAILED" ? "red" : "gold"}>{v}</Tag>
          },
          { title: "Hits", dataIndex: "hits_count", width: 90, render: (v) => (v === null || v === undefined ? "-" : v) },
          { title: "Run Time", dataIndex: "execution_time_ms", width: 110, render: (v) => (v ? `${v} ms` : "-") },
          { title: "Summary", dataIndex: "findings_summary", ellipsis: true }
        ]}
      />
    </div>
  );

  const commentsTab = (
    <div style={{ paddingTop: 8 }}>
      <Space style={{ marginBottom: 10 }}>
        <Button icon={<ReloadOutlined />} loading={commentsLoading} onClick={loadComments}>
          Refresh
        </Button>
      </Space>

      <Card size="small" style={{ marginBottom: 12 }}>
        <Input.TextArea
          value={commentText}
          onChange={(e) => setCommentText(e.target.value)}
          placeholder="Add an internal comment... (Enter submits, Shift+Enter for newline)"
          autoSize={{ minRows: 3, maxRows: 8 }}
          onPressEnter={(e) => {
            if (e.shiftKey) return;
            e.preventDefault();
            document.getElementById("sakti-add-comment-btn")?.click();
          }}
        />
        <div style={{ marginTop: 10, display: "flex", justifyContent: "flex-end" }}>
          <Button
            id="sakti-add-comment-btn"
            type="primary"
            disabled={!commentText.trim() || !can("comment:articles") || !selectedArticleId}
            onClick={async () => {
              if (!selectedArticleId) return;
              try {
                await addComment(selectedArticleId, { comment_text: commentText.trim(), is_internal: true });
                setCommentText("");
                await loadComments();
                message.success("Comment added");
              } catch (e) {
                message.error(e?.response?.data?.detail || "Failed to add comment");
              }
            }}
          >
            Add Comment
          </Button>
        </div>
      </Card>

      <div style={{ display: "grid", gap: 10 }}>
        {comments.map((c) => (
          <Card key={c.id} size="small">
            <Space style={{ justifyContent: "space-between", width: "100%" }}>
              <Space>
                <Tag>#{c.id}</Tag>
                <Text strong>{c.author_username || `User ${c.author_id}`}</Text>
                <Text type="secondary">{new Date(c.created_at).toLocaleString()}</Text>
                {c.is_internal ? <Tag color="gold">Internal</Tag> : <Tag>Public</Tag>}
              </Space>
              <Space>
                <Button
                  size="small"
                  disabled={!can("comment:articles")}
                  onClick={() => {
                    setEditingComment(c);
                    setEditingText(c.comment_text);
                  }}
                >
                  Edit
                </Button>
                <Button
                  size="small"
                  danger
                  disabled={!can("comment:articles")}
                  onClick={() => {
                    Modal.confirm({
                      title: "Delete comment?",
                      okText: "Delete",
                      okButtonProps: { danger: true },
                      onOk: async () => {
                        await deleteComment(selectedArticleId, c.id);
                        await loadComments();
                        message.success("Deleted");
                      }
                    });
                  }}
                >
                  Delete
                </Button>
              </Space>
            </Space>
            <div style={{ marginTop: 8, whiteSpace: "pre-wrap" }}>{c.comment_text}</div>
          </Card>
        ))}
      </div>

      <Modal
        title={editingComment ? `Edit Comment #${editingComment.id}` : "Edit Comment"}
        open={!!editingComment}
        onCancel={() => {
          setEditingComment(null);
          setEditingText("");
        }}
        onOk={async () => {
          if (!editingComment) return;
          await updateComment(selectedArticleId, editingComment.id, { comment_text: editingText });
          setEditingComment(null);
          setEditingText("");
          await loadComments();
          message.success("Updated");
        }}
      >
        <Input.TextArea
          value={editingText}
          onChange={(e) => setEditingText(e.target.value)}
          autoSize={{ minRows: 4, maxRows: 10 }}
        />
      </Modal>
    </div>
  );

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>Article Queue</h1>
          <div className="page-subtitle">Triage, analyze, and move intelligence through the Sakti workflow.</div>
        </div>
        <Space>
          <Button
            icon={<ReloadOutlined />}
            onClick={async () => {
              await Promise.all([loadStats(), loadSources(), loadArticles()]);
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
        {tiles.map((tile) => (
          <Card
            key={tile.key}
            className={`tile ${activeTile === tile.key ? "active" : ""}`}
            hoverable
            onClick={() => applyTile(tile.key)}
          >
            <div className="tile-label">{tile.label}</div>
            <div className="tile-value">{tile.value}</div>
          </Card>
        ))}
      </div>

      <div className="panel">
        <div className="table-toolbar" style={{ gap: 12, flexWrap: "wrap" }}>
          <Space wrap>
            <Select
              placeholder="Status"
              allowClear
              value={filters.status}
              onChange={(value) => {
                setPage(1);
                setFilters((prev) => ({ ...prev, status: value || null }));
              }}
              options={statusOptions}
              style={{ width: 200 }}
            />
            <Select
              placeholder="Source"
              allowClear
              value={filters.source_id}
              onChange={(value) => {
                setPage(1);
                setFilters((prev) => ({ ...prev, source_id: value || null }));
              }}
              options={sourceOptions}
              style={{ width: 260 }}
            />
            <Input
              allowClear
              placeholder="Search title/content"
              value={filters.search}
              prefix={<SearchOutlined />}
              onChange={(e) => {
                setPage(1);
                setFilters((prev) => ({ ...prev, search: e.target.value }));
              }}
              style={{ width: 280 }}
            />
          </Space>

          <Space wrap>
            <Switch
              checked={filters.unread_only}
              onChange={(v) => {
                setPage(1);
                setFilters((prev) => ({ ...prev, unread_only: v }));
              }}
              checkedChildren="Unread"
              unCheckedChildren="All"
            />
            <Switch
              checked={filters.high_priority_only}
              onChange={(v) => {
                setPage(1);
                setFilters((prev) => ({ ...prev, high_priority_only: v }));
              }}
              checkedChildren="Priority"
              unCheckedChildren="All"
            />
            <Switch
              checked={filters.sla_breached}
              onChange={(v) => {
                setPage(1);
                setFilters((prev) => ({ ...prev, sla_breached: v }));
              }}
              checkedChildren="SLA"
              unCheckedChildren="All"
            />
          </Space>
        </div>

        <div style={{ marginTop: 10 }}>{bulkMenu}</div>

        <Table
          rowKey="id"
          columns={columns}
          dataSource={articles}
          loading={loading}
          rowSelection={{ selectedRowKeys, onChange: setSelectedRowKeys }}
          pagination={{
            current: page,
            pageSize,
            total,
            showSizeChanger: true,
            onChange: (p, ps) => {
              setPage(p);
              setPageSize(ps);
            }
          }}
        />
      </div>

      <Drawer title="Filter by Source" open={sourceDrawerOpen} onClose={() => setSourceDrawerOpen(false)} width={380}>
        <div style={{ display: "grid", gap: 12 }}>
          {sourceStats.map((source) => (
            <Card
              key={source.source_id}
              className="tile"
              hoverable
              onClick={() => {
                setFilters((prev) => ({ ...prev, status: null, source_id: source.source_id }));
                setActiveTile("SOURCES");
                setPage(1);
                setSourceDrawerOpen(false);
              }}
            >
              <div className="tile-label">{source.name}</div>
              <div className="tile-value">{source.article_count}</div>
            </Card>
          ))}
        </div>
      </Drawer>

      <Drawer
        open={detailOpen}
        onClose={() => {
          setDetailOpen(false);
          setSelectedArticleId(null);
          setSelectedArticle(null);
          setDetailTab("summary");
        }}
        width={720}
        placement="right"
        title={
          <div style={{ display: "flex", flexDirection: "column" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
              <Text strong style={{ fontSize: 16 }}>
                {selectedArticle?.title || "Article"}
              </Text>
              {selectedArticle?.is_high_priority ? <Tag color="orange">Priority</Tag> : null}
              {selectedArticle && !selectedArticle.is_read ? <Tag color="blue">Unread</Tag> : null}
            </div>
            <Text type="secondary">
              {selectedArticle?.published_at ? new Date(selectedArticle.published_at).toLocaleString() : "-"} •{" "}
              {sources.find((s) => s.id === selectedArticle?.source_id)?.name || "Unknown source"}
            </Text>
          </div>
        }
      >
        <Tabs
          activeKey={detailTab}
          onChange={setDetailTab}
          items={[
            { key: "summary", label: "Summary", children: summaryTab },
            { key: "intel", label: "Intelligence", children: intelligenceTab },
            { key: "hunts", label: "Hunts", children: huntsTab },
            { key: "comments", label: "Comments", children: commentsTab },
            { key: "raw", label: "Raw", children: rawTab }
          ]}
        />
      </Drawer>
    </div>
  );
}
