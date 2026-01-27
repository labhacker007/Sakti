import React, { useEffect, useMemo, useState } from "react";
import {
  Button,
  Divider,
  Input,
  Segmented,
  Select,
  Space,
  Spin,
  Tabs,
  Tag,
  Tooltip
} from "antd";
import {
  fetchSources,
  fetchSourceStats,
  ingestAllSources,
  ingestSource
} from "../api/sources";
import { fetchArticle, fetchArticles, markRead } from "../api/articles";
import {
  EyeOutlined,
  FireOutlined,
  ReadOutlined,
  ReloadOutlined,
  StarOutlined
} from "@ant-design/icons";

const formatDate = (value) => {
  if (!value) return "Unpublished";
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  return parsed.toLocaleString();
};

const snippet = (text, length = 180) => {
  if (!text) return "";
  const cleaned = text.replace(/\s+/g, " ").trim();
  return cleaned.length > length ? `${cleaned.slice(0, length)}...` : cleaned;
};

export default function News() {
  const [sources, setSources] = useState([]);
  const [sourceStats, setSourceStats] = useState({});
  const [selectedSource, setSelectedSource] = useState({ id: null, name: "All Sources" });
  const [articles, setArticles] = useState([]);
  const [selectedArticle, setSelectedArticle] = useState(null);
  const [search, setSearch] = useState("");
  const [viewFilter, setViewFilter] = useState("unread");
  const [loading, setLoading] = useState(false);
  const [ingesting, setIngesting] = useState(false);
  const [layoutMode, setLayoutMode] = useState("list");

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
  };

  const loadArticles = async () => {
    setLoading(true);
    try {
      const params = {
        unread_only: viewFilter === "unread",
        high_priority_only: viewFilter === "priority",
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
  }, [selectedSource, viewFilter, search]);

  const handleSelectArticle = async (article) => {
    setSelectedArticle(article);
    try {
      await markRead(article.id, true);
    } catch (err) {
      // ignore
    }
    const fresh = await fetchArticle(article.id);
    setSelectedArticle(fresh);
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

  const filteredSources = useMemo(() => {
    return [
      { id: null, name: "All Sources", description: "Unified feed" },
      ...sources
    ];
  }, [sources]);

  const sourceMap = useMemo(() => {
    const map = {};
    sources.forEach((source) => {
      map[source.id] = source.name;
    });
    return map;
  }, [sources]);

  const articleCount = articles.length;

  return (
    <div className="page news-page">
      <div className="news-shell">
        <aside className="news-sidebar">
          <div className="sidebar-header">
            <div className="sidebar-title">News & Feeds</div>
            <Button size="small" onClick={handleIngestAll} loading={ingesting}>
              Sync All
            </Button>
          </div>
          <Input.Search
            placeholder="Search articles, threats, vendors"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            allowClear
          />
          <div className="sidebar-section">
            <div className="section-label">Quick filters</div>
            <div className="quick-filter">
              <button
                className={`filter-chip ${selectedSource?.id === null ? "active" : ""}`}
                onClick={() => setSelectedSource({ id: null, name: "All Sources" })}
              >
                All Sources
                <span className="chip-count">
                  {Object.values(sourceStats).reduce(
                    (sum, stat) => sum + (stat.article_count || 0),
                    0
                  )}
                </span>
              </button>
              <button
                className={`filter-chip ${viewFilter === "priority" ? "active" : ""}`}
                onClick={() => setViewFilter("priority")}
              >
                High Priority
                <span className="chip-count">
                  {articles.filter((item) => item.is_high_priority).length}
                </span>
              </button>
              <button className="filter-chip" disabled>
                Saved
                <span className="chip-count">0</span>
              </button>
            </div>
          </div>
          <Divider style={{ margin: "16px 0" }} />
          <div className="sidebar-section">
            <div className="section-label">Sources</div>
            <div className="source-list">
              {filteredSources.map((source) => (
                <div
                  key={source.id ?? "all"}
                  className={`source-row ${
                    selectedSource?.id === source.id ? "active" : ""
                  }`}
                  onClick={() => setSelectedSource(source)}
                >
                  <div>
                    <div className="source-name">{source.name}</div>
                    <div className="source-meta">{source.description || source.url}</div>
                  </div>
                  {source.id ? (
                    <Space>
                      <span className="source-count">
                        {sourceStats[source.id]?.article_count ?? 0}
                      </span>
                      <Tooltip title="Sync">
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
                    </Space>
                  ) : (
                    <span className="source-count">{articleCount}</span>
                  )}
                </div>
              ))}
            </div>
          </div>
        </aside>

        <section className="news-main">
          <div className="news-toolbar">
            <div>
              <div className="news-title">{selectedSource?.name || "All Sources"}</div>
              <div className="news-subtitle">{articleCount} articles</div>
            </div>
            <Space size="middle" wrap>
              <Segmented
                value={viewFilter}
                onChange={setViewFilter}
                options={[
                  {
                    label: (
                      <Space>
                        <ReadOutlined />
                        Unread
                      </Space>
                    ),
                    value: "unread"
                  },
                  {
                    label: (
                      <Space>
                        <EyeOutlined />
                        All
                      </Space>
                    ),
                    value: "all"
                  },
                  {
                    label: (
                      <Space>
                        <FireOutlined />
                        Priority
                      </Space>
                    ),
                    value: "priority"
                  }
                ]}
              />
              <Segmented
                value={layoutMode}
                onChange={setLayoutMode}
                options={[
                  { label: "List", value: "list" },
                  { label: "Compact", value: "compact" }
                ]}
              />
              <Select
                defaultValue="7d"
                options={[
                  { label: "Last 7 days", value: "7d" },
                  { label: "Last 30 days", value: "30d" },
                  { label: "All time", value: "all" }
                ]}
              />
              <Button icon={<ReloadOutlined />} onClick={loadArticles} />
            </Space>
          </div>

          <div className="news-body">
            <div className={`news-list ${layoutMode}`}>
              {loading ? (
                <Spin />
              ) : (
                articles.map((article) => (
                  <div
                    key={article.id}
                    className={`news-card ${
                      selectedArticle?.id === article.id ? "active" : ""
                    } ${article.is_read ? "read" : ""}`}
                    onClick={() => handleSelectArticle(article)}
                  >
                    <div className="news-card-header">
                      <Tag>{article.status}</Tag>
                      {article.is_high_priority && (
                        <Tag color="orange">High Priority</Tag>
                      )}
                      <span>{formatDate(article.published_at)}</span>
                    </div>
                    <div className="news-card-title">{article.title}</div>
                    <div className="news-card-source">
                      {sourceMap[article.source_id] || "Source"}
                    </div>
                    <div className="news-card-summary">
                      {snippet(article.summary || article.normalized_content)}
                    </div>
                  </div>
                ))
              )}
            </div>

            <div className="news-reader">
              {selectedArticle ? (
                <>
                  <div className="reader-header">
                    <Button type="text" size="small">
                      Back to list
                    </Button>
                    <Space>
                      <Button icon={<StarOutlined />}>Save</Button>
                      <Button href={selectedArticle.url} target="_blank">
                        Original
                      </Button>
                      <Button type="primary">Triage</Button>
                    </Space>
                  </div>
                  <div className="reader-meta">
                    <Tag>{selectedArticle.status}</Tag>
                    {selectedArticle.is_high_priority && (
                      <Tag color="orange">High Priority</Tag>
                    )}
                    <span>{formatDate(selectedArticle.published_at)}</span>
                  </div>
                  <h2 className="reader-title">{selectedArticle.title}</h2>
                  <Tabs
                    defaultActiveKey="executive"
                    items={[
                      {
                        key: "executive",
                        label: "Executive Summary",
                        children: (
                          <div className="reader-content">
                            {selectedArticle.executive_summary ||
                              selectedArticle.summary ||
                              "No executive summary yet."}
                          </div>
                        )
                      },
                      {
                        key: "technical",
                        label: "Technical Report",
                        children: (
                          <div className="reader-content">
                            {selectedArticle.technical_summary ||
                              selectedArticle.summary ||
                              "No technical report yet."}
                          </div>
                        )
                      },
                      {
                        key: "iocs",
                        label: "IOCs & TTPs",
                        children: (
                          <div className="reader-content">
                            Intelligence extraction will appear here once processed.
                          </div>
                        )
                      }
                    ]}
                  />
                </>
              ) : (
                <div className="reader-empty">
                  Select an article to read the details.
                </div>
              )}
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
