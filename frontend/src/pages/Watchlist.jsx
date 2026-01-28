import React, { useCallback, useEffect, useState } from "react";
import { Alert, Button, Card, Input, Space, Switch, Table, Tag, Typography, message } from "antd";
import { DeleteOutlined, ReloadOutlined } from "@ant-design/icons";

import {
  addWatchlistKeyword,
  deleteWatchlistKeyword,
  fetchWatchlist,
  refreshWatchlistScan,
  toggleWatchlistKeyword
} from "../api/watchlist";

const { Text } = Typography;

export default function Watchlist() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [keywords, setKeywords] = useState([]);
  const [newKeyword, setNewKeyword] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchWatchlist();
      setKeywords(data.items || data.keywords || data || []);
    } catch (e) {
      setError(e?.response?.data?.detail || "Failed to load watchlist");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const columns = [
    { title: "Keyword", dataIndex: "keyword", render: (v) => <Text className="mono">{v}</Text> },
    {
      title: "Active",
      dataIndex: "is_active",
      width: 120,
      render: (v, r) => (
        <Switch
          checked={!!v}
          onChange={async (checked) => {
            await toggleWatchlistKeyword(r.id, checked);
            await load();
          }}
        />
      )
    },
    {
      title: "Actions",
      width: 120,
      render: (_, r) => (
        <Button
          danger
          icon={<DeleteOutlined />}
          onClick={async () => {
            await deleteWatchlistKeyword(r.id);
            message.success("Deleted");
            await load();
          }}
        />
      )
    }
  ];

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>Watchlist</h1>
          <div className="page-subtitle">Keywords that tag ingested articles as high priority.</div>
        </div>
        <Space>
          <Button icon={<ReloadOutlined />} onClick={load}>
            Refresh
          </Button>
          <Button
            onClick={async () => {
              await refreshWatchlistScan();
              message.success("Rescanned articles");
            }}
          >
            Re-scan Articles
          </Button>
        </Space>
      </div>

      {error ? (
        <Alert type="error" showIcon message="Failed to load" description={error} style={{ marginBottom: 12 }} />
      ) : null}

      <div className="panel">
        <Card size="small" title="Add Keyword" style={{ marginBottom: 12 }}>
          <Space style={{ width: "100%" }}>
            <Input
              placeholder="e.g. ransomware, CVE-2025-1234, APT29"
              value={newKeyword}
              onChange={(e) => setNewKeyword(e.target.value)}
              onPressEnter={async () => {
                const kw = newKeyword.trim();
                if (!kw) return;
                await addWatchlistKeyword(kw);
                setNewKeyword("");
                message.success("Added");
                await load();
              }}
            />
            <Button
              type="primary"
              disabled={!newKeyword.trim()}
              onClick={async () => {
                const kw = newKeyword.trim();
                if (!kw) return;
                await addWatchlistKeyword(kw);
                setNewKeyword("");
                message.success("Added");
                await load();
              }}
            >
              Add
            </Button>
          </Space>
          <div style={{ marginTop: 8 }}>
            <Tag color="blue">Enter</Tag> adds a keyword. Keywords are applied at ingestion time.
          </div>
        </Card>

        <Table rowKey="id" columns={columns} dataSource={keywords} loading={loading} pagination={false} />
      </div>
    </div>
  );
}

