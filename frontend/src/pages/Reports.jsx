import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  Alert,
  Button,
  Card,
  Drawer,
  Form,
  Input,
  Modal,
  Select,
  Space,
  Table,
  Tag,
  Typography,
  message
} from "antd";
import { DownloadOutlined, EyeOutlined, PlusOutlined, ReloadOutlined } from "@ant-design/icons";

import { fetchArticles } from "../api/articles";
import { createReport, exportReportPdf, getReport, listReports, publishReport } from "../api/reports";

const { Text } = Typography;

const REPORT_TYPES = [
  { value: "executive", label: "Executive" },
  { value: "technical", label: "Technical" },
  { value: "comprehensive", label: "Comprehensive" }
];

export default function Reports() {
  const [reports, setReports] = useState([]);
  const [reportsTotal, setReportsTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);

  const [createOpen, setCreateOpen] = useState(false);
  const [creating, setCreating] = useState(false);
  const [form] = Form.useForm();

  const [articles, setArticles] = useState([]);
  const [articlesTotal, setArticlesTotal] = useState(0);
  const [articlePage, setArticlePage] = useState(1);
  const [articlePageSize, setArticlePageSize] = useState(20);
  const [selectedArticleIds, setSelectedArticleIds] = useState([]);
  const [articlesLoading, setArticlesLoading] = useState(false);

  const [viewOpen, setViewOpen] = useState(false);
  const [selectedReport, setSelectedReport] = useState(null);
  const [selectedReportLoading, setSelectedReportLoading] = useState(false);

  const loadReports = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const offset = (page - 1) * pageSize;
      const data = await listReports({ limit: pageSize, offset });
      setReports(data.items || []);
      setReportsTotal(data.total || 0);
    } catch (e) {
      setError(e?.response?.data?.detail || "Failed to load reports");
    } finally {
      setLoading(false);
    }
  }, [page, pageSize]);

  const loadReviewedArticles = useCallback(async () => {
    setArticlesLoading(true);
    try {
      const offset = (articlePage - 1) * articlePageSize;
      const data = await fetchArticles({ status: "REVIEWED", limit: articlePageSize, offset });
      setArticles(data.items || []);
      setArticlesTotal(data.total || 0);
    } finally {
      setArticlesLoading(false);
    }
  }, [articlePage, articlePageSize]);

  useEffect(() => {
    loadReports();
  }, [loadReports]);

  useEffect(() => {
    if (!createOpen) return;
    loadReviewedArticles();
  }, [createOpen, loadReviewedArticles]);

  const reportColumns = useMemo(
    () => [
      { title: "ID", dataIndex: "id", width: 70, render: (v) => <Tag>#{v}</Tag> },
      { title: "Title", dataIndex: "title" },
      { title: "Type", dataIndex: "report_type", width: 140, render: (v) => <Tag>{v}</Tag> },
      { title: "Status", dataIndex: "status", width: 120, render: (v) => <Tag color={v === "PUBLISHED" ? "green" : "gold"}>{v}</Tag> },
      {
        title: "Actions",
        width: 180,
        render: (_, r) => (
          <Space>
            <Button
              size="small"
              icon={<EyeOutlined />}
              onClick={async () => {
                setSelectedReportLoading(true);
                setViewOpen(true);
                try {
                  const data = await getReport(r.id);
                  setSelectedReport(data);
                } catch (e) {
                  message.error(e?.response?.data?.detail || "Failed to load report");
                } finally {
                  setSelectedReportLoading(false);
                }
              }}
            >
              View
            </Button>
            <Button
              size="small"
              icon={<DownloadOutlined />}
              onClick={async () => {
                try {
                  const blob = await exportReportPdf(r.id);
                  const url = window.URL.createObjectURL(blob);
                  const a = document.createElement("a");
                  a.href = url;
                  a.download = `report_${r.id}.pdf`;
                  document.body.appendChild(a);
                  a.click();
                  document.body.removeChild(a);
                  window.URL.revokeObjectURL(url);
                } catch (e) {
                  message.error(e?.response?.data?.detail || "Export failed");
                }
              }}
            />
            {r.status !== "PUBLISHED" ? (
              <Button
                size="small"
                type="primary"
                onClick={async () => {
                  try {
                    await publishReport(r.id, {});
                    message.success("Published");
                    await loadReports();
                  } catch (e) {
                    message.error(e?.response?.data?.detail || "Publish failed");
                  }
                }}
              >
                Publish
              </Button>
            ) : null}
          </Space>
        )
      }
    ],
    [loadReports]
  );

  const articleColumns = [
    { title: "ID", dataIndex: "id", width: 70, render: (v) => <Tag>#{v}</Tag> },
    { title: "Title", dataIndex: "title" }
  ];

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>Reports</h1>
          <div className="page-subtitle">Generate and publish reports from reviewed intelligence.</div>
        </div>
        <Space>
          <Button icon={<ReloadOutlined />} onClick={loadReports}>
            Refresh
          </Button>
          <Button type="primary" icon={<PlusOutlined />} onClick={() => setCreateOpen(true)}>
            Create Report
          </Button>
        </Space>
      </div>

      {error ? (
        <Alert type="error" showIcon message="Failed to load" description={error} style={{ marginBottom: 12 }} />
      ) : null}

      <div className="panel">
        <Table
          rowKey="id"
          columns={reportColumns}
          dataSource={reports}
          loading={loading}
          pagination={{
            current: page,
            pageSize,
            total: reportsTotal,
            showSizeChanger: true,
            onChange: (p, ps) => {
              setPage(p);
              setPageSize(ps);
            }
          }}
        />
      </div>

      <Modal
        title="Create Report"
        open={createOpen}
        onCancel={() => {
          setCreateOpen(false);
          form.resetFields();
          setSelectedArticleIds([]);
        }}
        onOk={async () => {
          const values = await form.validateFields();
          if (selectedArticleIds.length === 0) {
            message.warning("Select at least one article");
            return;
          }
          setCreating(true);
          try {
            await createReport({
              title: values.title,
              report_type: values.report_type,
              article_ids: selectedArticleIds,
              use_genai: false
            });
            message.success("Report created");
            setCreateOpen(false);
            form.resetFields();
            setSelectedArticleIds([]);
            await loadReports();
          } catch (e) {
            message.error(e?.response?.data?.detail || "Create failed");
          } finally {
            setCreating(false);
          }
        }}
        okButtonProps={{ loading: creating }}
        width={900}
      >
        <Form form={form} layout="vertical" initialValues={{ report_type: "executive" }}>
          <Form.Item name="title" label="Title" rules={[{ required: true, message: "Title required" }]}>
            <Input placeholder="Weekly TI Summary" />
          </Form.Item>
          <Form.Item name="report_type" label="Report Type" rules={[{ required: true }]}>
            <Select options={REPORT_TYPES} />
          </Form.Item>
        </Form>

        <Card size="small" title="Select Reviewed Articles" extra={<Text type="secondary">{selectedArticleIds.length} selected</Text>}>
          <Table
            rowKey="id"
            size="small"
            columns={articleColumns}
            dataSource={articles}
            loading={articlesLoading}
            rowSelection={{
              selectedRowKeys: selectedArticleIds,
              onChange: setSelectedArticleIds
            }}
            pagination={{
              current: articlePage,
              pageSize: articlePageSize,
              total: articlesTotal,
              showSizeChanger: true,
              onChange: (p, ps) => {
                setArticlePage(p);
                setArticlePageSize(ps);
              }
            }}
          />
        </Card>
      </Modal>

      <Drawer
        open={viewOpen}
        onClose={() => {
          setViewOpen(false);
          setSelectedReport(null);
        }}
        width={780}
        placement="right"
        title={
          <Space>
            <Text strong>{selectedReport ? selectedReport.title : "Report"}</Text>
            {selectedReport?.status ? <Tag color={selectedReport.status === "PUBLISHED" ? "green" : "gold"}>{selectedReport.status}</Tag> : null}
          </Space>
        }
      >
        {selectedReportLoading ? (
          <Alert type="info" showIcon message="Loading report..." />
        ) : selectedReport ? (
          <>
            <Text type="secondary">Type: {selectedReport.report_type} • Version: {selectedReport.version}</Text>
            <div style={{ marginTop: 12 }} />
            <Card size="small">
              <pre style={{ whiteSpace: "pre-wrap", margin: 0 }}>{selectedReport.content}</pre>
            </Card>
          </>
        ) : (
          <Alert type="info" showIcon message="No report selected" />
        )}
      </Drawer>
    </div>
  );
}

