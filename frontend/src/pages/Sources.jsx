import React, { useEffect, useMemo, useState } from "react";
import {
  Button,
  Card,
  Divider,
  Input,
  List,
  message,
  Modal,
  Select,
  Space,
  Switch,
  Tag
} from "antd";
import {
  CheckCircleOutlined,
  DatabaseOutlined,
  PauseCircleOutlined,
  SafetyCertificateOutlined
} from "@ant-design/icons";
import {
  fetchSources,
  createSource,
  updateSource,
  ingestSource,
  ingestAllSources,
  seedRecommendedSources
} from "../api/sources";
import {
  addWatchlistKeyword,
  deleteWatchlistKeyword,
  fetchWatchlist,
  refreshWatchlistScan,
  toggleWatchlistKeyword
} from "../api/watchlist";

const sourceTypes = [
  { label: "RSS", value: "rss" },
  { label: "Atom", value: "atom" },
  { label: "Article URL", value: "url" },
  { label: "HTML", value: "html" }
];

export default function Sources() {
  const [sources, setSources] = useState([]);
  const [loading, setLoading] = useState(false);
  const [adding, setAdding] = useState(false);
  const [sourceFilter, setSourceFilter] = useState("all");
  const [keywords, setKeywords] = useState([]);
  const [keywordInput, setKeywordInput] = useState("");
  const [form, setForm] = useState({
    name: "",
    description: "",
    url: "",
    feed_type: "rss",
    high_fidelity: false,
    headers: "{}"
  });

  const loadSources = async () => {
    setLoading(true);
    try {
      const data = await fetchSources();
      setSources(data);
    } finally {
      setLoading(false);
    }
  };

  const loadKeywords = async () => {
    const data = await fetchWatchlist();
    setKeywords(data);
  };

  useEffect(() => {
    loadSources();
    loadKeywords();
  }, []);

  const stats = useMemo(() => {
    const total = sources.length;
    const highFidelity = sources.filter((s) => s.high_fidelity).length;
    const inactive = sources.filter((s) => !s.is_active).length;
    return { total, highFidelity, inactive };
  }, [sources]);

  const filteredSources = useMemo(() => {
    if (sourceFilter === "high") {
      return sources.filter((s) => s.high_fidelity);
    }
    if (sourceFilter === "inactive") {
      return sources.filter((s) => !s.is_active);
    }
    return sources;
  }, [sources, sourceFilter]);

  const handleAddSource = async () => {
    let headers = null;
    try {
      headers = form.headers ? JSON.parse(form.headers) : null;
    } catch (err) {
      Modal.error({ title: "Invalid headers JSON" });
      return;
    }

    await createSource({
      name: form.name,
      description: form.description,
      url: form.url,
      feed_type: form.feed_type,
      high_fidelity: form.high_fidelity,
      headers
    });

    setAdding(false);
    setForm({
      name: "",
      description: "",
      url: "",
      feed_type: "rss",
      high_fidelity: false,
      headers: "{}"
    });
    await loadSources();
  };

  const handleAddKeyword = async () => {
    if (!keywordInput.trim()) return;
    await addWatchlistKeyword(keywordInput.trim());
    setKeywordInput("");
    await loadKeywords();
  };

  const handleToggleSource = async (source, key, value) => {
    await updateSource(source.id, { [key]: value });
    await loadSources();
    message.success("Source updated");
  };

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>Sources & Watchlist</h1>
          <div className="page-subtitle">
            Manage threat intel sources and keyword matchers that flag high-priority content.
          </div>
        </div>
        <Space>
          <Button
            onClick={async () => {
              await ingestAllSources();
              await loadSources();
              message.success("Ingestion triggered for all active sources");
            }}
          >
            Sync All
          </Button>
          <Button
            onClick={async () => {
              const res = await seedRecommendedSources();
              await loadSources();
              message.success(
                `Added ${res.created} sources (updated ${res.updated ?? 0}, skipped ${res.skipped})`
              );
            }}
          >
            Add Recommended
          </Button>
          <Button type="primary" onClick={() => setAdding(true)}>
            Add Source
          </Button>
        </Space>
      </div>

      <div className="tile-row">
        <Card
          className={`tile ${sourceFilter === "all" ? "active" : ""}`}
          hoverable
          onClick={() => setSourceFilter("all")}
        >
          <div className="tile-icon">
            <DatabaseOutlined />
          </div>
          <div className="tile-label">Total Sources</div>
          <div className="tile-value">{stats.total}</div>
        </Card>
        <Card
          className={`tile ${sourceFilter === "high" ? "active" : ""}`}
          hoverable
          onClick={() => setSourceFilter("high")}
        >
          <div className="tile-icon">
            <SafetyCertificateOutlined />
          </div>
          <div className="tile-label">High Fidelity</div>
          <div className="tile-value">{stats.highFidelity}</div>
        </Card>
        <Card
          className={`tile ${sourceFilter === "inactive" ? "active" : ""}`}
          hoverable
          onClick={() => setSourceFilter("inactive")}
        >
          <div className="tile-icon">
            <PauseCircleOutlined />
          </div>
          <div className="tile-label">Inactive</div>
          <div className="tile-value">{stats.inactive}</div>
        </Card>
      </div>

      <div className="panel-grid">
        <Card className="panel" title="Sources" loading={loading}>
          <div className="list-actions-header">
            <span className="list-actions-label">Active</span>
            <span className="list-actions-label">High Fidelity</span>
            <span className="list-actions-label">Ingest</span>
          </div>
          <List
            dataSource={filteredSources}
            renderItem={(source) => (
              <List.Item
                actions={[
                  <div key="active" className="list-action">
                    <Switch
                      checked={source.is_active}
                      onChange={(value) => handleToggleSource(source, "is_active", value)}
                    />
                    <div className="list-action-caption">
                      {source.is_active ? (
                        <span>
                          <CheckCircleOutlined /> On
                        </span>
                      ) : (
                        "Off"
                      )}
                    </div>
                  </div>,
                  <div key="hf" className="list-action">
                    <Switch
                      checked={source.high_fidelity}
                      onChange={(value) => handleToggleSource(source, "high_fidelity", value)}
                    />
                    <div className="list-action-caption">
                      {source.high_fidelity ? "Auto-triage" : "Manual"}
                    </div>
                  </div>,
                  <Button
                    key="sync"
                    size="small"
                    onClick={async () => {
                      await ingestSource(source.id);
                      await loadSources();
                      message.success(`Ingested: ${source.name}`);
                    }}
                  >
                    Sync
                  </Button>
                ]}
              >
                <List.Item.Meta
                  title={
                    <Space>
                      <span>{source.name}</span>
                      <Tag color="blue">{source.feed_type?.toUpperCase()}</Tag>
                      {source.high_fidelity && <Tag color="blue">High Fidelity</Tag>}
                      {!source.is_active && <Tag color="default">Inactive</Tag>}
                    </Space>
                  }
                  description={
                    <div>
                      <div>{source.description || source.url}</div>
                      <div style={{ color: "var(--text-muted)", fontSize: 12, marginTop: 4 }}>
                        {source.url}
                        {source.last_fetched
                          ? ` - last fetched: ${new Date(source.last_fetched).toLocaleString()}`
                          : ""}
                        {source.fetch_error ? ` - error: ${source.fetch_error}` : ""}
                      </div>
                    </div>
                  }
                />
              </List.Item>
            )}
          />
        </Card>

        <Card className="panel" title="Priority Keywords">
          <div className="panel-subtitle">
            Any article containing these keywords is tagged as high priority during ingestion.
          </div>
          <div style={{ display: "flex", gap: 8, marginTop: 12 }}>
            <Input
              placeholder="Add keyword or phrase"
              value={keywordInput}
              onChange={(e) => setKeywordInput(e.target.value)}
              onPressEnter={handleAddKeyword}
            />
            <Button type="primary" onClick={handleAddKeyword}>
              Add
            </Button>
          </div>
          <Divider style={{ margin: "16px 0" }} />
          <List
            dataSource={keywords}
            locale={{ emptyText: "No keywords yet." }}
            renderItem={(keyword) => (
              <List.Item
                actions={[
                  <Switch
                    key="toggle"
                    checked={keyword.is_active}
                    onChange={async (value) => {
                      await toggleWatchlistKeyword(keyword.id, value);
                      await loadKeywords();
                    }}
                  />,
                  <Button
                    key="delete"
                    type="text"
                    danger
                    onClick={async () => {
                      await deleteWatchlistKeyword(keyword.id);
                      await loadKeywords();
                    }}
                  >
                    Remove
                  </Button>
                ]}
              >
                <List.Item.Meta
                  title={keyword.keyword}
                  description={keyword.is_active ? "Active" : "Disabled"}
                />
              </List.Item>
            )}
          />
          <Divider style={{ margin: "16px 0" }} />
          <Button
            onClick={async () => {
              await refreshWatchlistScan();
              await loadKeywords();
            }}
          >
            Re-scan Articles
          </Button>
        </Card>
      </div>

      <Modal
        title="Add Source"
        open={adding}
        onCancel={() => setAdding(false)}
        onOk={handleAddSource}
        okText="Save"
      >
        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          <Input
            placeholder="Name"
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
          />
          <Input
            placeholder="Description"
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
          />
          <Input
            placeholder="Feed URL"
            value={form.url}
            onChange={(e) => setForm({ ...form, url: e.target.value })}
          />
          <Select
            value={form.feed_type}
            onChange={(value) => setForm({ ...form, feed_type: value })}
            options={sourceTypes}
          />
          <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
            <span>High fidelity</span>
            <Switch
              checked={form.high_fidelity}
              onChange={(value) => setForm({ ...form, high_fidelity: value })}
            />
          </div>
          <Input.TextArea
            rows={4}
            placeholder='Headers JSON (e.g. {"Authorization": "Bearer ..."})'
            value={form.headers}
            onChange={(e) => setForm({ ...form, headers: e.target.value })}
          />
        </div>
      </Modal>
    </div>
  );
}
