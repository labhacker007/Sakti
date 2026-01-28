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
  Tooltip,
  message
} from "antd";
import {
  fetchSources,
  fetchSourceStats,
  ingestAllSources,
  ingestSource
} from "../api/sources";
import { fetchArticle, fetchArticles, markRead, summarizeArticle, extractIntelligence } from "../api/articles";
import { fetchIntelligence } from "../api/intelligence";
import {
  EyeOutlined,
  FireOutlined,
  ReadOutlined,
  ReloadOutlined,
  StarOutlined
} from "@ant-design/icons";
import { useAuthStore } from "../store/auth";
import { useNavigate } from "react-router-dom";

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
  const navigate = useNavigate();
  const permissions = useAuthStore((s) => s.permissions);
  const [sources, setSources] = useState([]);
  const [sourceStats, setSourceStats] = useState({});
  const [selectedSource, setSelectedSource] = useState({ id: null, name: "All Sources" });
  const [articles, setArticles] = useState([]);
  const [selectedArticle, setSelectedArticle] = useState(null);
  const [selectedIntel, setSelectedIntel] = useState([]);
  const [readerLoading, setReaderLoading] = useState(false);
  const [intelLoading, setIntelLoading] = useState(false);
  const [summaryLoading, setSummaryLoading] = useState(false);
  const [search, setSearch] = useState("");
  const [viewFilter, setViewFilter] = useState("unread");
  const [loading, setLoading] = useState(false);
  const [ingesting, setIngesting] = useState(false);
  const [layoutMode, setLayoutMode] = useState("list"); // list | compact | cards
  const [timeRange, setTimeRange] = useState("7d");
  const [sortBy, setSortBy] = useState("date"); // date | priority | source

  const hasPermission = (permission) => {
    const perms = permissions?.api_permissions || [];
    if (perms.includes("*")) return true;
    if (perms.includes(permission)) return true;
    const category = permission.split(":")[0];
    if (perms.includes(`${category}:*`)) return true;
    return false;
  };

  const canSummarize = hasPermission("analyze:articles");
  const canExtract = hasPermission("extract:intelligence");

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
        time_range: timeRange,
        limit: 50,
        offset: 0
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
    setSelectedIntel([]);
    loadArticles();
  }, [selectedSource, viewFilter, search, timeRange]);

  const handleSelectArticle = async (article) => {
    setReaderLoading(true);
    setSelectedArticle(article);
    setSelectedIntel([]);
    try {
      await markRead(article.id, true);
    } catch (err) {
      // Ignore mark-read errors (e.g. token race). Reader still works.
    }

    try {
      const fresh = await fetchArticle(article.id);
      setSelectedArticle(fresh);

      // Auto-generate summaries when permitted and missing.
      if (canSummarize && !fresh.executive_summary && !fresh.technical_summary) {
        setSummaryLoading(true);
        try {
          await summarizeArticle(article.id);
          const updated = await fetchArticle(article.id);
          setSelectedArticle(updated);
        } catch (err) {
          // Don't toast on permission errors; viewer roles cannot generate summaries.
          if (err?.response?.status && err.response.status !== 403) {
            message.error("Failed to generate summaries");
          }
        } finally {
          setSummaryLoading(false);
        }
      }

      // Load intelligence; if empty and permitted, extract once.
      setIntelLoading(true);
      try {
        const intel = await fetchIntelligence({ article_id: article.id, limit: 200, offset: 0 });
        setSelectedIntel(intel.items || []);
        if ((intel.total || 0) === 0 && canExtract) {
          try {
            await extractIntelligence(article.id);
            const intel2 = await fetchIntelligence({ article_id: article.id, limit: 200, offset: 0 });
            setSelectedIntel(intel2.items || []);
          } catch (err) {
            if (err?.response?.status && err.response.status !== 403) {
              message.error("Failed to extract intelligence");
            }
          }
        }
      } finally {
        setIntelLoading(false);
      }
    } finally {
      setReaderLoading(false);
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

  const sortedArticles = useMemo(() => {
    const list = [...articles];
    if (sortBy === "priority") {
      list.sort((a, b) => Number(Boolean(b.is_high_priority)) - Number(Boolean(a.is_high_priority)));
      return list;
    }
    if (sortBy === "source") {
      list.sort((a, b) => (sourceMap[a.source_id] || "").localeCompare(sourceMap[b.source_id] || ""));
      return list;
    }
    // Default: date (already sorted by backend, but keep stable)
    return list;
  }, [articles, sortBy, sourceMap]);

  const articleCount = sortedArticles.length;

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
                  { label: "Cards", value: "cards" },
                  { label: "Compact", value: "compact" }
                ]}
              />
              <Select
                value={timeRange}
                onChange={setTimeRange}
                options={[
                  { label: "Last 24h", value: "24h" },
                  { label: "Last 7 days", value: "7d" },
                  { label: "Last 30 days", value: "30d" },
                  { label: "Last 90 days", value: "90d" },
                  { label: "All time", value: "all" }
                ]}
              />
              <Select
                value={sortBy}
                onChange={setSortBy}
                options={[
                  { label: "By date", value: "date" },
                  { label: "By priority", value: "priority" },
                  { label: "By source", value: "source" }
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
                sortedArticles.map((article) => (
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
              {readerLoading ? (
                <div style={{ display: "grid", placeItems: "center", minHeight: 260 }}>
                  <Spin />
                </div>
              ) : selectedArticle ? (
                <>
                  <div className="reader-header">
                    <Button type="text" size="small" onClick={() => setSelectedArticle(null)}>
                      Back to list
                    </Button>
                    <Space>
                      <Tooltip title="Saved articles are not implemented yet">
                        <Button icon={<StarOutlined />} disabled>
                          Save
                        </Button>
                      </Tooltip>
                      <Button href={selectedArticle.url} target="_blank">
                        Original
                      </Button>
                      <Button
                        type="primary"
                        onClick={() => navigate(`/articles?article_id=${selectedArticle.id}`)}
                      >
                        Triage
                      </Button>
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
                            {summaryLoading ? <Spin /> : null}
                            {selectedArticle.executive_summary ||
                              selectedArticle.summary ||
                              "No executive summary yet."}
                            {canSummarize && !selectedArticle.executive_summary ? (
                              <div style={{ marginTop: 12 }}>
                                <Button
                                  size="small"
                                  onClick={async () => {
                                    setSummaryLoading(true);
                                    try {
                                      await summarizeArticle(selectedArticle.id);
                                      const updated = await fetchArticle(selectedArticle.id);
                                      setSelectedArticle(updated);
                                      message.success("Summaries generated");
                                    } catch (err) {
                                      message.error("Failed to generate summaries");
                                    } finally {
                                      setSummaryLoading(false);
                                    }
                                  }}
                                >
                                  Generate summaries
                                </Button>
                              </div>
                            ) : null}
                          </div>
                        )
                      },
                      {
                        key: "technical",
                        label: "Technical Report",
                        children: (
                          <div className="reader-content">
                            {summaryLoading ? <Spin /> : null}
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
                            <Space style={{ marginBottom: 12 }}>
                              <Button
                                size="small"
                                onClick={async () => {
                                  setIntelLoading(true);
                                  try {
                                    const intel = await fetchIntelligence({
                                      article_id: selectedArticle.id,
                                      limit: 200,
                                      offset: 0
                                    });
                                    setSelectedIntel(intel.items || []);
                                  } finally {
                                    setIntelLoading(false);
                                  }
                                }}
                              >
                                Refresh
                              </Button>
                              <Button
                                size="small"
                                disabled={!canExtract}
                                onClick={async () => {
                                  setIntelLoading(true);
                                  try {
                                    await extractIntelligence(selectedArticle.id);
                                    const intel = await fetchIntelligence({
                                      article_id: selectedArticle.id,
                                      limit: 200,
                                      offset: 0
                                    });
                                    setSelectedIntel(intel.items || []);
                                    message.success("Extraction complete");
                                  } catch (err) {
                                    message.error("Extraction failed");
                                  } finally {
                                    setIntelLoading(false);
                                  }
                                }}
                              >
                                Extract now
                              </Button>
                            </Space>
                            {intelLoading ? (
                              <Spin />
                            ) : selectedIntel.length ? (
                              <div className="intel-list">
                                {selectedIntel.map((item) => (
                                  <div key={item.id} className="intel-row">
                                    <div className="intel-left">
                                      <Tag color={item.intelligence_type === "IOC" ? "blue" : "purple"}>
                                        {item.intelligence_type}
                                      </Tag>
                                      {item.mitre_id ? <Tag color="orange">{item.mitre_id}</Tag> : null}
                                      {item.meta?.ioc_type ? (
                                        <Tag>{String(item.meta.ioc_type).toUpperCase()}</Tag>
                                      ) : null}
                                    </div>
                                    <div className="intel-value mono">{item.value}</div>
                                    <div className="intel-right">
                                      <Tag color={item.confidence >= 80 ? "green" : item.confidence >= 50 ? "blue" : "red"}>
                                        {item.confidence}%
                                      </Tag>
                                    </div>
                                  </div>
                                ))}
                              </div>
                            ) : (
                              <div style={{ color: "var(--text-muted)" }}>
                                No extracted intelligence yet.
                                {!canExtract ? " (Your role cannot run extraction.)" : ""}
                              </div>
                            )}
                          </div>
                        )
                      },
                      {
                        key: "original",
                        label: "Original Content",
                        children: (
                          <div className="reader-content" style={{ whiteSpace: "pre-wrap" }}>
                            {selectedArticle.normalized_content || selectedArticle.raw_content || ""}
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
