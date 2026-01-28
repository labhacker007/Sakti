import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  Alert,
  Button,
  Card,
  Input,
  Modal,
  Select,
  Space,
  Table,
  Tag,
  Typography,
  message
} from "antd";
import { CheckCircleOutlined, CloseCircleOutlined, ReloadOutlined, SearchOutlined } from "@ant-design/icons";

import {
  batchReviewIntelligence,
  deleteIntelligenceItem,
  fetchIntelligence,
  fetchIntelligenceSummary,
  reviewIntelligenceItem
} from "../api/intelligence";

const { Text } = Typography;

const TYPE_OPTIONS = [
  { value: "IOC", label: "IOC" },
  { value: "TTP", label: "TTP" },
  { value: "ATLAS", label: "ATLAS" }
];

const STATUS_OPTIONS = [
  { value: "pending", label: "Pending" },
  { value: "reviewed", label: "Reviewed" },
  { value: "false_positive", label: "False Positive" }
];

export default function Intelligence() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(50);
  const [selectedRowKeys, setSelectedRowKeys] = useState([]);

  const [filters, setFilters] = useState({
    intel_type: null,
    status: null,
    search: ""
  });

  const loadSummary = useCallback(async () => {
    const data = await fetchIntelligenceSummary();
    setStats(data);
  }, []);

  const loadList = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const offset = (page - 1) * pageSize;
      const data = await fetchIntelligence({
        intel_type: filters.intel_type || undefined,
        status: filters.status || undefined,
        search: filters.search || undefined,
        limit: pageSize,
        offset
      });
      setItems(data.items || []);
      setTotal(data.total || 0);
    } catch (e) {
      setError(e?.response?.data?.detail || "Failed to load intelligence");
    } finally {
      setLoading(false);
    }
  }, [filters, page, pageSize]);

  useEffect(() => {
    loadSummary();
  }, [loadSummary]);

  useEffect(() => {
    loadList();
  }, [loadList]);

  const tiles = useMemo(() => {
    if (!stats) return [];
    return [
      { key: "total", label: "Total", value: stats.total || 0 },
      { key: "iocs", label: "IOCs", value: stats.iocs || 0 },
      { key: "ttps", label: "TTPs", value: stats.ttps || 0 },
      { key: "atlas", label: "ATLAS", value: stats.atlas || 0 },
      { key: "pending", label: "Pending", value: stats.pending || 0 },
      { key: "reviewed", label: "Reviewed", value: stats.reviewed || 0 },
      { key: "false_positive", label: "False+", value: stats.false_positives || 0 }
    ];
  }, [stats]);

  const columns = [
    {
      title: "Type",
      dataIndex: "intelligence_type",
      width: 90,
      render: (v) => <Tag>{v}</Tag>
    },
    {
      title: "Value",
      dataIndex: "value",
      render: (v) => (
        <Space>
          <Text className="mono" copyable={{ text: v }}>
            {v}
          </Text>
        </Space>
      )
    },
    {
      title: "Confidence",
      dataIndex: "confidence",
      width: 110,
      render: (v) => <Tag color={v >= 80 ? "green" : v >= 50 ? "blue" : "orange"}>{v}%</Tag>
    },
    {
      title: "MITRE",
      dataIndex: "mitre_id",
      width: 110,
      render: (v) => (v ? <Tag color="purple">{v}</Tag> : "-")
    },
    {
      title: "Article",
      width: 260,
      render: (_, r) => (
        <Space direction="vertical" size={0}>
          <Text>{r.article_title || `Article #${r.article_id}`}</Text>
          <Text type="secondary" style={{ fontSize: 12 }}>
            {r.article_status || "-"}
          </Text>
        </Space>
      )
    },
    {
      title: "Status",
      width: 120,
      render: (_, r) => {
        if (r.is_false_positive) return <Tag color="red">False+</Tag>;
        if (r.is_reviewed) return <Tag color="green">Reviewed</Tag>;
        return <Tag>Pending</Tag>;
      }
    },
    {
      title: "Actions",
      width: 140,
      render: (_, r) => (
        <Space>
          <Button
            size="small"
            icon={<CheckCircleOutlined />}
            disabled={r.is_reviewed && !r.is_false_positive}
            onClick={async () => {
              await reviewIntelligenceItem(r.id, { is_reviewed: true, is_false_positive: false });
              message.success("Approved");
              await Promise.all([loadSummary(), loadList()]);
            }}
          />
          <Button
            size="small"
            danger
            icon={<CloseCircleOutlined />}
            disabled={r.is_false_positive}
            onClick={async () => {
              await reviewIntelligenceItem(r.id, { is_reviewed: true, is_false_positive: true });
              message.success("Marked false positive");
              await Promise.all([loadSummary(), loadList()]);
            }}
          />
          <Button
            size="small"
            danger
            onClick={() => {
              Modal.confirm({
                title: "Delete item?",
                okText: "Delete",
                okButtonProps: { danger: true },
                onOk: async () => {
                  await deleteIntelligenceItem(r.id);
                  message.success("Deleted");
                  await Promise.all([loadSummary(), loadList()]);
                }
              });
            }}
          >
            Delete
          </Button>
        </Space>
      )
    }
  ];

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>Intelligence</h1>
          <div className="page-subtitle">Review extracted IOCs and techniques. Approve, mark false positives, and export for hunting.</div>
        </div>
        <Space>
          <Button
            icon={<ReloadOutlined />}
            onClick={async () => {
              await Promise.all([loadSummary(), loadList()]);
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
          <Card key={t.key} className="tile">
            <div className="tile-label">{t.label}</div>
            <div className="tile-value">{t.value}</div>
          </Card>
        ))}
      </div>

      <div className="panel" style={{ marginTop: 12 }}>
        <div className="table-toolbar" style={{ gap: 12, flexWrap: "wrap" }}>
          <Space wrap>
            <Select
              placeholder="Type"
              allowClear
              value={filters.intel_type}
              onChange={(v) => {
                setPage(1);
                setFilters((prev) => ({ ...prev, intel_type: v || null }));
              }}
              options={TYPE_OPTIONS}
              style={{ width: 180 }}
            />
            <Select
              placeholder="Status"
              allowClear
              value={filters.status}
              onChange={(v) => {
                setPage(1);
                setFilters((prev) => ({ ...prev, status: v || null }));
              }}
              options={STATUS_OPTIONS}
              style={{ width: 180 }}
            />
            <Input
              allowClear
              placeholder="Search value"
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
            <Button
              disabled={selectedRowKeys.length === 0}
              icon={<CheckCircleOutlined />}
              onClick={async () => {
                await batchReviewIntelligence(selectedRowKeys, { is_reviewed: true, is_false_positive: false });
                message.success(`Approved ${selectedRowKeys.length}`);
                setSelectedRowKeys([]);
                await Promise.all([loadSummary(), loadList()]);
              }}
            >
              Approve
            </Button>
            <Button
              danger
              disabled={selectedRowKeys.length === 0}
              icon={<CloseCircleOutlined />}
              onClick={async () => {
                await batchReviewIntelligence(selectedRowKeys, { is_reviewed: true, is_false_positive: true });
                message.success(`Marked false+ ${selectedRowKeys.length}`);
                setSelectedRowKeys([]);
                await Promise.all([loadSummary(), loadList()]);
              }}
            >
              False+
            </Button>
          </Space>
        </div>

        <Table
          rowKey="id"
          columns={columns}
          dataSource={items}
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
    </div>
  );
}

