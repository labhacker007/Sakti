import React, { useEffect, useMemo, useState } from "react";
import {
  Button,
  Card,
  Drawer,
  Select,
  Space,
  Table,
  Tag,
  Tooltip
} from "antd";
import { fetchArticles, fetchArticleStats } from "../api/articles";
import { fetchSourceStats, fetchSources } from "../api/sources";
import { ReloadOutlined } from "@ant-design/icons";

const statusLabels = {
  NEW: "New",
  IN_ANALYSIS: "In Analysis",
  NEED_TO_HUNT: "Need to Hunt",
  HUNT_GENERATED: "Hunt Generated",
  REVIEWED: "Reviewed",
  ARCHIVED: "Archived"
};

export default function Articles() {
  const [stats, setStats] = useState(null);
  const [articles, setArticles] = useState([]);
  const [sources, setSources] = useState([]);
  const [sourceStats, setSourceStats] = useState([]);
  const [loading, setLoading] = useState(false);
  const [filters, setFilters] = useState({
    status: null,
    source_id: null,
    high_priority_only: false,
    sla_breached: false
  });
  const [activeTile, setActiveTile] = useState("TOTAL");
  const [drawerOpen, setDrawerOpen] = useState(false);

  const loadStats = async () => {
    const data = await fetchArticleStats();
    setStats(data);
  };

  const loadSources = async () => {
    const [sourceData, statsData] = await Promise.all([
      fetchSources(),
      fetchSourceStats()
    ]);
    setSources(sourceData);
    setSourceStats(statsData);
  };

  const loadArticles = async () => {
    setLoading(true);
    try {
      const data = await fetchArticles({
        status: filters.status || undefined,
        source_id: filters.source_id || undefined,
        high_priority_only: filters.high_priority_only || undefined,
        sla_breached: filters.sla_breached || undefined,
        limit: 50
      });
      setArticles(data.items);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadStats();
    loadSources();
  }, []);

  useEffect(() => {
    loadArticles();
  }, [filters]);

  const tiles = useMemo(() => {
    if (!stats) return [];
    return [
      { key: "TOTAL", label: "Total", value: stats.total },
      { key: "NEW", label: "New", value: stats.status_counts.NEW || 0 },
      { key: "IN_ANALYSIS", label: "In Analysis", value: stats.status_counts.IN_ANALYSIS || 0 },
      { key: "NEED_TO_HUNT", label: "Need to Hunt", value: stats.status_counts.NEED_TO_HUNT || 0 },
      { key: "HUNT_GENERATED", label: "Hunt Generated", value: stats.status_counts.HUNT_GENERATED || 0 },
      { key: "REVIEWED", label: "Reviewed", value: stats.status_counts.REVIEWED || 0 },
      { key: "HIGH_PRIORITY", label: "High Priority", value: stats.high_priority },
      { key: "SLA", label: "SLA Breaches", value: stats.sla_breaches },
      { key: "SOURCES", label: "Sources", value: stats.sources },
      { key: "ARCHIVED", label: "Archived", value: stats.status_counts.ARCHIVED || 0 }
    ];
  }, [stats]);

  const applyTile = (tileKey) => {
    setActiveTile(tileKey);
    if (tileKey === "TOTAL") {
      setFilters({ status: null, source_id: null, high_priority_only: false, sla_breached: false });
      return;
    }
    if (tileKey === "HIGH_PRIORITY") {
      setFilters({ status: null, source_id: null, high_priority_only: true, sla_breached: false });
      return;
    }
    if (tileKey === "SLA") {
      setFilters({ status: null, source_id: null, high_priority_only: false, sla_breached: true });
      return;
    }
    if (tileKey === "SOURCES") {
      setDrawerOpen(true);
      return;
    }
    if (statusLabels[tileKey]) {
      setFilters({ status: tileKey, source_id: null, high_priority_only: false, sla_breached: false });
    }
  };

  const sourceOptions = sources.map((source) => ({
    label: source.name,
    value: source.id
  }));

  const columns = [
    {
      title: "Title",
      dataIndex: "title",
      key: "title",
      render: (text) => <span>{text}</span>
    },
    {
      title: "Source",
      dataIndex: "source_id",
      key: "source",
      render: (sourceId) => sources.find((s) => s.id === sourceId)?.name || "Unknown"
    },
    {
      title: "Status",
      dataIndex: "status",
      key: "status",
      render: (value) => <Tag>{statusLabels[value] || value}</Tag>
    },
    {
      title: "Priority",
      dataIndex: "is_high_priority",
      key: "priority",
      render: (value) => (value ? <Tag color="orange">High</Tag> : <Tag>Normal</Tag>)
    },
    {
      title: "Published",
      dataIndex: "published_at",
      key: "published",
      render: (value) => (value ? new Date(value).toLocaleString() : "-")
    },
    {
      title: "Actions",
      key: "actions",
      render: () => (
        <Space>
          <Button size="small">View</Button>
        </Space>
      )
    }
  ];

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>Article Queue</h1>
          <div className="page-subtitle">
            Review and triage threat intelligence articles from monitored feeds.
          </div>
        </div>
        <Space>
          <Button icon={<ReloadOutlined />} onClick={() => {
            loadStats();
            loadArticles();
          }}>
            Refresh
          </Button>
        </Space>
      </div>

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
        <div className="table-toolbar">
          <Space>
            <Select
              placeholder="Status"
              allowClear
              value={filters.status}
              onChange={(value) => setFilters((prev) => ({ ...prev, status: value }))}
              options={Object.entries(statusLabels).map(([key, label]) => ({
                label,
                value: key
              }))}
              style={{ width: 180 }}
            />
            <Select
              placeholder="Source"
              allowClear
              value={filters.source_id}
              onChange={(value) => setFilters((prev) => ({ ...prev, source_id: value }))}
              options={sourceOptions}
              style={{ width: 220 }}
            />
          </Space>
          <Tooltip title="Filters apply based on your role permissions">
            <Tag>Filters</Tag>
          </Tooltip>
        </div>
        <Table
          rowKey="id"
          columns={columns}
          dataSource={articles}
          loading={loading}
          pagination={{ pageSize: 10 }}
        />
      </div>

      <Drawer
        title="Filter by Source"
        open={drawerOpen}
        onClose={() => setDrawerOpen(false)}
        width={360}
      >
        {sourceStats.map((source) => (
          <Card
            key={source.source_id}
            className="tile"
            hoverable
            style={{ marginBottom: 12 }}
            onClick={() => {
              setFilters({
                status: null,
                source_id: source.source_id,
                high_priority_only: false,
                sla_breached: false
              });
              setActiveTile("SOURCES");
              setDrawerOpen(false);
            }}
          >
            <div className="tile-label">{source.name}</div>
            <div className="tile-value">{source.article_count}</div>
          </Card>
        ))}
      </Drawer>
    </div>
  );
}
