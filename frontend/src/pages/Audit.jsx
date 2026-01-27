import React, { useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import {
  Alert,
  Button,
  Card,
  DatePicker,
  Descriptions,
  Divider,
  Drawer,
  Input,
  message,
  Row,
  Col,
  Select,
  Space,
  Spin,
  Statistic,
  Switch,
  Table,
  Tag,
  Tooltip,
  Typography
} from "antd";
import {
  DownloadOutlined,
  EyeOutlined,
  ReloadOutlined,
  SwapOutlined
} from "@ant-design/icons";
import dayjs from "dayjs";

import { TimezoneContext } from "../context/TimezoneContext.jsx";
import {
  exportAuditLogs,
  getAuditActions,
  getAuditLogDetail,
  getAuditLogs,
  getAuditStats,
  getAuditUsers
} from "../api/audit";

const { RangePicker } = DatePicker;
const { Text } = Typography;

const RESOURCE_OPTIONS = [
  { value: "auth", label: "Auth" },
  { value: "users", label: "Users" },
  { value: "sources", label: "Sources" },
  { value: "watchlist", label: "Watchlist" },
  { value: "article", label: "Articles" },
  { value: "system", label: "System" }
];

const SEVERITY_OPTIONS = [
  { value: "info", label: "Info" },
  { value: "warning", label: "Warning" },
  { value: "error", label: "Error" }
];

function tagColorForSeverity(sev) {
  if (sev === "warning") return "orange";
  if (sev === "error") return "red";
  return "blue";
}

function tagColorForResult(result) {
  return result === "success" ? "green" : "red";
}

function downloadBlob(blob, filename) {
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  window.URL.revokeObjectURL(url);
}

export default function Audit() {
  const { timezone } = useContext(TimezoneContext);

  const [loading, setLoading] = useState(true);
  const [statsLoading, setStatsLoading] = useState(true);
  const [logs, setLogs] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(50);

  const [dateRange, setDateRange] = useState([dayjs().subtract(7, "day"), dayjs()]);
  const [userFilter, setUserFilter] = useState(null);
  const [actionFilter, setActionFilter] = useState(null);
  const [resourceFilter, setResourceFilter] = useState(null);
  const [severityFilter, setSeverityFilter] = useState(null);
  const [searchQuery, setSearchQuery] = useState("");

  const [users, setUsers] = useState([]);
  const [actionTypes, setActionTypes] = useState([]);

  const [drawerVisible, setDrawerVisible] = useState(false);
  const [selectedLog, setSelectedLog] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);

  const [exporting, setExporting] = useState(false);
  const [autoRefresh, setAutoRefresh] = useState(false);

  const [stats, setStats] = useState({
    total_events: 0,
    events_today: 0,
    failed_logins_24h: 0,
    active_users_24h: 0,
    top_actions: []
  });

  const prevTotalRef = useRef(0);
  const intervalRef = useRef(null);

  const filtersParams = useMemo(() => {
    const [start, end] = dateRange || [];
    return {
      page,
      page_size: pageSize,
      start_date: start ? start.format("YYYY-MM-DD") : undefined,
      end_date: end ? end.format("YYYY-MM-DD") : undefined,
      user_id: userFilter || undefined,
      action: actionFilter || undefined,
      resource_type: resourceFilter || undefined,
      severity: severityFilter || undefined,
      search: searchQuery?.trim() ? searchQuery.trim() : undefined
    };
  }, [dateRange, page, pageSize, userFilter, actionFilter, resourceFilter, severityFilter, searchQuery]);

  const loadFilters = useCallback(async () => {
    try {
      const [u, a] = await Promise.all([getAuditUsers(), getAuditActions()]);
      setUsers(u);
      setActionTypes(a);
    } catch (err) {
      message.error("Failed to load audit filter options");
    }
  }, []);

  const loadStats = useCallback(async () => {
    setStatsLoading(true);
    try {
      const s = await getAuditStats();
      setStats(s);
    } catch (err) {
      // keep UI responsive even if stats fail
    } finally {
      setStatsLoading(false);
    }
  }, []);

  const loadLogs = useCallback(
    async (opts = { notifyNew: true }) => {
      setLoading(true);
      try {
        const data = await getAuditLogs(filtersParams);
        setLogs(data.logs || []);
        setTotal(data.total || 0);

        if (opts.notifyNew && !autoRefresh) {
          const prev = prevTotalRef.current || 0;
          if (prev && data.total > prev) {
            message.info(`New audit events: +${data.total - prev}`);
          }
          prevTotalRef.current = data.total;
        } else {
          prevTotalRef.current = data.total;
        }
      } catch (err) {
        message.error("Failed to load audit logs");
      } finally {
        setLoading(false);
      }
    },
    [filtersParams, autoRefresh]
  );

  useEffect(() => {
    loadFilters();
    loadStats();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    loadLogs({ notifyNew: true });
  }, [loadLogs]);

  useEffect(() => {
    if (!autoRefresh) {
      if (intervalRef.current) window.clearInterval(intervalRef.current);
      intervalRef.current = null;
      return;
    }

    intervalRef.current = window.setInterval(() => {
      loadLogs({ notifyNew: false });
      loadStats();
    }, 10000);

    return () => {
      if (intervalRef.current) window.clearInterval(intervalRef.current);
      intervalRef.current = null;
    };
  }, [autoRefresh, loadLogs, loadStats]);

  const clearFilters = () => {
    setDateRange([dayjs().subtract(7, "day"), dayjs()]);
    setUserFilter(null);
    setActionFilter(null);
    setResourceFilter(null);
    setSeverityFilter(null);
    setSearchQuery("");
    setPage(1);
  };

  const showLogDetail = async (record) => {
    setDrawerVisible(true);
    setSelectedLog(null);
    setDetailLoading(true);
    try {
      const full = await getAuditLogDetail(record.id);
      setSelectedLog(full);
    } catch (err) {
      message.error("Failed to load audit log detail");
      setSelectedLog(record);
    } finally {
      setDetailLoading(false);
    }
  };

  const handleExport = async () => {
    setExporting(true);
    try {
      const [start, end] = dateRange || [];
      const params = {
        start_date: start ? start.format("YYYY-MM-DD") : undefined,
        end_date: end ? end.format("YYYY-MM-DD") : undefined,
        user_id: userFilter || undefined,
        action: actionFilter || undefined,
        resource_type: resourceFilter || undefined,
        severity: severityFilter || undefined,
        search: searchQuery?.trim() ? searchQuery.trim() : undefined
      };

      const resp = await exportAuditLogs(params);
      const filename = `sakti_audit_logs_${params.start_date || "all"}_to_${params.end_date || "all"}.csv`;
      downloadBlob(resp.data, filename);
      message.success("Audit logs exported");
    } catch (err) {
      message.error("Export failed");
    } finally {
      setExporting(false);
    }
  };

  const columns = useMemo(
    () => [
      {
        title: "Time",
        dataIndex: "timestamp",
        key: "timestamp",
        width: 160,
        render: (ts) =>
          new Intl.DateTimeFormat("en-US", {
            timeZone: timezone,
            year: "numeric",
            month: "2-digit",
            day: "2-digit",
            hour: "2-digit",
            minute: "2-digit",
            second: "2-digit"
          }).format(new Date(ts))
      },
      {
        title: "User",
        key: "user",
        width: 180,
        render: (_, record) => (
          <Space direction="vertical" size={0}>
            <Text>{record.username || "system"}</Text>
            {record.is_impersonating ? (
              <Tag color="orange" icon={<SwapOutlined />} style={{ width: "fit-content" }}>
                as {record.effective_role}
              </Tag>
            ) : null}
          </Space>
        )
      },
      {
        title: "Action",
        dataIndex: "action",
        key: "action",
        width: 180,
        render: (_, record) => (
          <Tag color={tagColorForSeverity(record.severity)}>{record.action}</Tag>
        )
      },
      {
        title: "Resource",
        key: "resource",
        width: 160,
        render: (_, record) => (
          <Space direction="vertical" size={0}>
            <Text>{record.resource_type || "system"}</Text>
            {record.resource_id ? (
              <Text type="secondary" style={{ fontSize: 11 }}>
                #{record.resource_id}
              </Text>
            ) : null}
          </Space>
        )
      },
      {
        title: "Result",
        dataIndex: "result",
        key: "result",
        width: 90,
        render: (result) => <Tag color={tagColorForResult(result)}>{result === "success" ? "OK" : "FAIL"}</Tag>
      },
      {
        title: "IP",
        dataIndex: "ip_address",
        key: "ip",
        width: 140,
        ellipsis: true
      },
      {
        title: "",
        key: "actions",
        width: 80,
        render: (_, record) => (
          <Button type="link" size="small" icon={<EyeOutlined />} onClick={() => showLogDetail(record)}>
            View
          </Button>
        )
      }
    ],
    [timezone]
  );

  const expandable = {
    expandedRowRender: (record) => (
      <div style={{ paddingRight: 12 }}>
        <div style={{ display: "flex", gap: 16, flexWrap: "wrap" }}>
          <div>
            <Text type="secondary">Endpoint</Text>
            <div style={{ fontFamily: "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" }}>
              {record.endpoint || "-"}
            </div>
          </div>
          <div>
            <Text type="secondary">User Agent</Text>
            <div style={{ maxWidth: 720, wordBreak: "break-word" }}>{record.user_agent || "-"}</div>
          </div>
        </div>
      </div>
    ),
    rowExpandable: (record) => Boolean(record.endpoint || record.user_agent)
  };

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1 style={{ marginBottom: 2 }}>Audit Logs</h1>
          <div className="page-subtitle">Compliance + forensic trail. Filters are preserved for CSV export.</div>
        </div>
        <Space>
          <Tooltip title="Export CSV with current filters">
            <Button
              icon={<DownloadOutlined />}
              onClick={handleExport}
              loading={exporting}
            >
              Export CSV
            </Button>
          </Tooltip>
          <Tooltip title="Refresh">
            <Button
              icon={<ReloadOutlined />}
              onClick={() => {
                loadLogs({ notifyNew: false });
                loadStats();
              }}
            />
          </Tooltip>
        </Space>
      </div>

      <Row gutter={[12, 12]}>
        <Col xs={24} md={6}>
          <Card className="panel" bordered={false}>
            {statsLoading ? (
              <div style={{ display: "grid", placeItems: "center", minHeight: 90 }}>
                <Spin />
              </div>
            ) : (
              <Statistic title="Total Events" value={stats.total_events} />
            )}
          </Card>
        </Col>
        <Col xs={24} md={6}>
          <Card className="panel" bordered={false}>
            {statsLoading ? (
              <div style={{ display: "grid", placeItems: "center", minHeight: 90 }}>
                <Spin />
              </div>
            ) : (
              <Statistic title="Events Today" value={stats.events_today} />
            )}
          </Card>
        </Col>
        <Col xs={24} md={6}>
          <Card className="panel" bordered={false}>
            {statsLoading ? (
              <div style={{ display: "grid", placeItems: "center", minHeight: 90 }}>
                <Spin />
              </div>
            ) : (
              <Statistic title="Failed Logins (24h)" value={stats.failed_logins_24h} />
            )}
          </Card>
        </Col>
        <Col xs={24} md={6}>
          <Card className="panel" bordered={false}>
            {statsLoading ? (
              <div style={{ display: "grid", placeItems: "center", minHeight: 90 }}>
                <Spin />
              </div>
            ) : (
              <Statistic title="Active Users (24h)" value={stats.active_users_24h} />
            )}
          </Card>
        </Col>
      </Row>

      <Card className="panel" bordered={false} style={{ marginTop: 12 }}>
        <Row gutter={[10, 10]} align="middle">
          <Col xs={24} md={10}>
            <Space direction="vertical" size={4} style={{ width: "100%" }}>
              <Text type="secondary">Date Range</Text>
              <RangePicker
                style={{ width: "100%" }}
                value={dateRange}
                onChange={(v) => {
                  setDateRange(v);
                  setPage(1);
                }}
                allowClear={false}
              />
            </Space>
          </Col>

          <Col xs={24} md={7}>
            <Space direction="vertical" size={4} style={{ width: "100%" }}>
              <Text type="secondary">User</Text>
              <Select
                style={{ width: "100%" }}
                allowClear
                placeholder="All"
                value={userFilter}
                onChange={(v) => {
                  setUserFilter(v || null);
                  setPage(1);
                }}
                options={users.map((u) => ({
                  value: u.id,
                  label: `${u.username}${u.email ? ` (${u.email})` : ""}`
                }))}
              />
            </Space>
          </Col>

          <Col xs={24} md={7}>
            <Space direction="vertical" size={4} style={{ width: "100%" }}>
              <Text type="secondary">Action</Text>
              <Select
                style={{ width: "100%" }}
                allowClear
                placeholder="All"
                value={actionFilter}
                onChange={(v) => {
                  setActionFilter(v || null);
                  setPage(1);
                }}
                options={actionTypes.map((a) => ({
                  value: a.value,
                  label: `${a.value.replaceAll("_", " ")}`
                }))}
              />
            </Space>
          </Col>

          <Col xs={24} md={7}>
            <Space direction="vertical" size={4} style={{ width: "100%" }}>
              <Text type="secondary">Resource</Text>
              <Select
                style={{ width: "100%" }}
                allowClear
                placeholder="All"
                value={resourceFilter}
                onChange={(v) => {
                  setResourceFilter(v || null);
                  setPage(1);
                }}
                options={RESOURCE_OPTIONS}
              />
            </Space>
          </Col>

          <Col xs={24} md={7}>
            <Space direction="vertical" size={4} style={{ width: "100%" }}>
              <Text type="secondary">Severity</Text>
              <Select
                style={{ width: "100%" }}
                allowClear
                placeholder="All"
                value={severityFilter}
                onChange={(v) => {
                  setSeverityFilter(v || null);
                  setPage(1);
                }}
                options={SEVERITY_OPTIONS}
              />
            </Space>
          </Col>

          <Col xs={24} md={10}>
            <Space direction="vertical" size={4} style={{ width: "100%" }}>
              <Text type="secondary">Search</Text>
              <Input
                value={searchQuery}
                onChange={(e) => {
                  setSearchQuery(e.target.value);
                }}
                onPressEnter={() => setPage(1)}
                placeholder="Search user/email/ip/endpoint/details..."
                allowClear
              />
            </Space>
          </Col>

          <Col xs={24} md={7}>
            <Space direction="vertical" size={4} style={{ width: "100%" }}>
              <Text type="secondary">Auto-refresh</Text>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <Switch checked={autoRefresh} onChange={setAutoRefresh} />
                <Button onClick={clearFilters}>Clear</Button>
              </div>
            </Space>
          </Col>
        </Row>

        <Divider style={{ margin: "14px 0" }} />

        <Table
          rowKey="id"
          columns={columns}
          dataSource={logs}
          loading={loading}
          size="middle"
          expandable={expandable}
          pagination={{
            current: page,
            pageSize,
            total,
            showSizeChanger: true,
            pageSizeOptions: [25, 50, 100, 200],
            onChange: (p, ps) => {
              setPage(p);
              setPageSize(ps);
            }
          }}
        />
      </Card>

      <Drawer
        open={drawerVisible}
        onClose={() => setDrawerVisible(false)}
        width={720}
        title="Audit Log Detail"
      >
        {detailLoading ? (
          <div style={{ display: "grid", placeItems: "center", minHeight: 240 }}>
            <Spin />
          </div>
        ) : selectedLog ? (
          <>
            {selectedLog.is_impersonating ? (
              <Alert
                type="warning"
                showIcon
                message="Impersonated action"
                description={`This action was performed by ${selectedLog.username} while viewing as ${selectedLog.effective_role}.`}
                style={{ marginBottom: 12 }}
              />
            ) : null}

            <Descriptions bordered size="small" column={1}>
              <Descriptions.Item label="Event ID">{selectedLog.id}</Descriptions.Item>
              <Descriptions.Item label="Timestamp">{selectedLog.timestamp}</Descriptions.Item>
              <Descriptions.Item label="User">
                {selectedLog.username}
                {selectedLog.email ? ` (${selectedLog.email})` : ""}
              </Descriptions.Item>
              <Descriptions.Item label="Role">
                {selectedLog.role || "-"}
                {selectedLog.is_impersonating ? (
                  <span>
                    {" "}
                    <Tag color="orange" icon={<SwapOutlined />}>
                      as {selectedLog.effective_role}
                    </Tag>
                  </span>
                ) : null}
              </Descriptions.Item>
              <Descriptions.Item label="Action">
                <Tag color={tagColorForSeverity(selectedLog.severity)}>{selectedLog.action}</Tag>
              </Descriptions.Item>
              <Descriptions.Item label="Resource">
                {selectedLog.resource_type}
                {selectedLog.resource_id ? ` #${selectedLog.resource_id}` : ""}
              </Descriptions.Item>
              <Descriptions.Item label="Result">
                <Tag color={tagColorForResult(selectedLog.result)}>{selectedLog.result}</Tag>
              </Descriptions.Item>
              <Descriptions.Item label="Endpoint">{selectedLog.endpoint || "-"}</Descriptions.Item>
              <Descriptions.Item label="IP Address">{selectedLog.ip_address || "-"}</Descriptions.Item>
              <Descriptions.Item label="User Agent">
                <div style={{ wordBreak: "break-word" }}>{selectedLog.user_agent || "-"}</div>
              </Descriptions.Item>
            </Descriptions>

            <Divider />

            <Text type="secondary">Event Data</Text>
            <pre
              style={{
                marginTop: 8,
                padding: 12,
                borderRadius: 10,
                background: "var(--surface-muted)",
                border: "1px solid var(--border)",
                overflow: "auto",
                maxHeight: 320
              }}
            >
              {JSON.stringify(selectedLog.request_data || {}, null, 2)}
            </pre>
          </>
        ) : (
          <div className="page-subtitle">No log selected.</div>
        )}
      </Drawer>
    </div>
  );
}
