import React, { useEffect, useMemo, useState } from "react";
import {
  Button,
  Divider,
  Input,
  Modal,
  Select,
  Spin,
  Switch,
  Tag,
  Tooltip
} from "antd";
import {
  createSource,
  fetchSourceStats,
  fetchSources,
  ingestAllSources,
  ingestSource
} from "../api/sources";
import { fetchArticle, fetchArticles, markRead } from "../api/articles";

const feedTypes = [
  { value: "rss", label: "RSS" },
  { value: "atom", label: "Atom" },
  { value: "html", label: "HTML" }
];

const formatDate = (value) => {
  if (!value) return "Unpublished";
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  return parsed.toLocaleString();
};

const snippet = (text, length = 160) => {
  if (!text) return "";
  const cleaned = text.replace(/\s+/g, " ").trim();
  return cleaned.length > length ? `${cleaned.slice(0, length)}...` : cleaned;
};

export default function News() {
  const [sources, setSources] = useState([]);
  const [sourceStats, setSourceStats] = useState({});
  const [selectedSource, setSelectedSource] = useState(null);
  const [articles, setArticles] = useState([]);
  const [selectedArticle, setSelectedArticle] = useState(null);
  const [search, setSearch] = useState("");
  const [muteText, setMuteText] = useState("");
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [highFidelityOnly, setHighFidelityOnly] = useState(false);
  const [loading, setLoading] = useState(false);
  const [ingesting, setIngesting] = useState(false);
  const [adding, setAdding] = useState(false);
  const [form, setForm] = useState({
    name: "",
    description: "",
    url: "",
    feed_type: "rss",
    high_fidelity: false,
    headers: "{}"
  });

  const filteredSources = useMemo(() => {
    const list = sources.filter((source) =>
      highFidelityOnly ? source.high_fidelity : true
    );
    return [
      {
        id: null,
        name: "All Sources",
        description: "Unified feed across all sources"
      },
      ...list
    ];
  }, [sources, highFidelityOnly]);

  const loadSources = async () => {
    const [sourceData, statsData] = await Promise.all([
      fetchSources(),
      fetchSourceStats()
    ]);
    const statsMap = {};
    statsData.forEach((stat) => {
      statsMap[stat.source_id] = stat;
    });
    setSources(sourceData);
    setSourceStats(statsMap);
    if (!selectedSource) {
      setSelectedSource({ id: null, name: "All Sources" });
    }
  };

  const loadArticles = async () => {
    setLoading(true);
    try {
      const params = {
        unread_only: unreadOnly,
        search: search || undefined,
        limit: 50
      };
      if (selectedSource?.id) {
        params.source_id = selectedSource.id;
      }
      const data = await fetchArticles(params);
      setArticles(data.items);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSources();
  }, []);

  useEffect(() => {
    setSelectedArticle(null);
    loadArticles();
  }, [selectedSource, unreadOnly, search]);

  const handleSelectArticle = async (article) => {
    setSelectedArticle(article);
    try {
      await markRead(article.id, true);
    } catch (err) {
      // Ignore for now
    }
    const fresh = await fetchArticle(article.id);
    setSelectedArticle(fresh);
  };

  const handleIngestSource = async (sourceId) => {
    setIngesting(true);
    try {
      await ingestSource(sourceId);
      await loadSources();
      await loadArticles();
    } finally {
      setIngesting(false);
    }
  };

  const handleIngestAll = async () => {
    setIngesting(true);
    try {
      await ingestAllSources();
      await loadSources();
      await loadArticles();
    } finally {
      setIngesting(false);
    }
  };

  const handleCreateSource = async () => {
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

  const mutedKeywords = useMemo(() => {
    return muteText
      .split(",")
      .map((entry) => entry.trim().toLowerCase())
      .filter(Boolean);
  }, [muteText]);

  const visibleArticles = useMemo(() => {
    if (mutedKeywords.length === 0) return articles;
    return articles.filter((article) => {
      const text = `${article.title} ${article.normalized_content || ""}`.toLowerCase();
      return !mutedKeywords.some((keyword) => text.includes(keyword));
    });
  }, [articles, mutedKeywords]);

  return (
    <div className="page">
      <h1>News & Feeds</h1>
      <div style={{ display: "flex", gap: 12, marginBottom: 16 }}>
        <Input.Search
          placeholder="Search articles, threats, vendors..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          style={{ maxWidth: 320 }}
          allowClear
        />
        <Input
          placeholder="Mute keywords (comma separated)"
          value={muteText}
          onChange={(e) => setMuteText(e.target.value)}
          style={{ maxWidth: 280 }}
          allowClear
        />
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <span style={{ color: "#94a3b8" }}>Unread only</span>
          <Switch checked={unreadOnly} onChange={setUnreadOnly} />
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <span style={{ color: "#94a3b8" }}>High fidelity</span>
          <Switch checked={highFidelityOnly} onChange={setHighFidelityOnly} />
        </div>
        <Button type="primary" onClick={handleIngestAll} loading={ingesting}>
          Ingest All
        </Button>
        <Button onClick={() => setAdding(true)}>Add Source</Button>
      </div>

      <div className="feed-layout">
        <div className="feed-panel">
          <div style={{ fontWeight: 600, marginBottom: 8 }}>Sources</div>
          <div className="feed-scroll">
            {filteredSources.length === 0 ? (
              <div style={{ color: "#94a3b8", padding: 12 }}>
                No sources yet. Add an RSS/Atom feed to start ingesting.
              </div>
            ) : (
              filteredSources.map((source) => (
                <div
                  key={source.id ?? "all"}
                  className={`source-item ${
                    selectedSource?.id === source.id ? "active" : ""
                  }`}
                  onClick={() => setSelectedSource(source)}
                >
                  <div>
                    <div>{source.name}</div>
                    <div style={{ color: "#94a3b8", fontSize: 12 }}>
                      {source.description || source.url}
                    </div>
                  </div>
                  {source.id ? (
                    <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                      <span className="mono" style={{ fontSize: 12 }}>
                        {sourceStats[source.id]?.article_count ?? 0}
                      </span>
                      {sourceStats[source.id]?.fetch_error && (
                        <Tag color="red">Error</Tag>
                      )}
                      <Tooltip title="Ingest now">
                        <Button
                          size="small"
                          onClick={(event) => {
                            event.stopPropagation();
                            handleIngestSource(source.id);
                          }}
                        >
                          Sync
                        </Button>
                      </Tooltip>
                    </div>
                  ) : (
                    <span className="mono" style={{ fontSize: 12 }}>
                      {Object.values(sourceStats).reduce(
                        (sum, stat) => sum + (stat.article_count || 0),
                        0
                      )}
                    </span>
                  )}
                </div>
              ))
            )}
          </div>
        </div>

        <div className="feed-panel">
          <div style={{ display: "flex", justifyContent: "space-between" }}>
            <div style={{ fontWeight: 600 }}>Articles</div>
            <div style={{ color: "#94a3b8", fontSize: 12 }}>
              {visibleArticles.length} items
            </div>
          </div>
          <Divider style={{ margin: "12px 0" }} />
          <div className="feed-scroll">
            {loading ? (
              <Spin />
            ) : (
              visibleArticles.map((article) => (
                <div
                  key={article.id}
                  className="article-item"
                  onClick={() => handleSelectArticle(article)}
                  style={{ opacity: article.is_read ? 0.65 : 1 }}
                >
                  <h4>{article.title}</h4>
                  <div className="article-meta">
                    <span>{formatDate(article.published_at)}</span>
                    <span>{article.status}</span>
                    {article.is_high_priority && (
                      <span className="badge priority">Priority</span>
                    )}
                  </div>
                  <div style={{ color: "#cbd5f5", fontSize: 12 }}>
                    {snippet(article.summary || article.normalized_content)}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="feed-panel">
          {selectedArticle ? (
            <>
              <h2 className="reader-title">{selectedArticle.title}</h2>
              <div className="article-meta" style={{ marginBottom: 12 }}>
                <Tag color="blue">{selectedArticle.status}</Tag>
                {selectedArticle.is_high_priority && (
                  <Tag color="orange">High Priority</Tag>
                )}
                <span>{formatDate(selectedArticle.published_at)}</span>
                <a href={selectedArticle.url} target="_blank" rel="noreferrer">
                  Original source
                </a>
              </div>
              <Divider style={{ margin: "12px 0" }} />
              <div className="reader-content">
                {selectedArticle.normalized_content ||
                  selectedArticle.raw_content ||
                  "No content available."}
              </div>
            </>
          ) : (
            <div style={{ color: "#94a3b8" }}>
              Select an article to read the summary and content.
            </div>
          )}
        </div>
      </div>

      <Modal
        title="Add Feed Source"
        open={adding}
        onCancel={() => setAdding(false)}
        onOk={handleCreateSource}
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
            options={feedTypes}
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
