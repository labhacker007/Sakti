import api from "./client";

export const fetchArticles = async (params = {}) => {
  const { data } = await api.get("/articles/triage", { params });
  return data;
};

export const fetchArticle = async (articleId) => {
  const { data } = await api.get(`/articles/${articleId}`);
  return data;
};

export const markRead = async (articleId, isRead) => {
  const { data } = await api.patch(`/articles/${articleId}/read`, { is_read: isRead });
  return data;
};

export const updateArticleStatus = async (articleId, status) => {
  const { data } = await api.patch(`/articles/${articleId}/status`, { status });
  return data;
};

export const updateArticleAnalysis = async (articleId, payload) => {
  const { data } = await api.patch(`/articles/${articleId}/analysis`, payload);
  return data;
};

export const summarizeArticle = async (articleId) => {
  const { data } = await api.post(`/articles/${articleId}/summarize`);
  return data;
};

export const extractIntelligence = async (articleId) => {
  const { data } = await api.post(`/articles/${articleId}/extract-intelligence`);
  return data;
};

export const batchUpdateStatus = async (articleIds, status) => {
  const { data } = await api.post("/articles/batch/status", { article_ids: articleIds, status });
  return data;
};

export const batchDeleteArticles = async (articleIds) => {
  const { data } = await api.post("/articles/batch/delete", { article_ids: articleIds });
  return data;
};

// Comments
export const fetchComments = async (articleId) => {
  const { data } = await api.get(`/articles/${articleId}/comments`);
  return data;
};

export const addComment = async (articleId, payload) => {
  const { data } = await api.post(`/articles/${articleId}/comments`, payload);
  return data;
};

export const updateComment = async (articleId, commentId, payload) => {
  const { data } = await api.patch(`/articles/${articleId}/comments/${commentId}`, payload);
  return data;
};

export const deleteComment = async (articleId, commentId) => {
  const { data } = await api.delete(`/articles/${articleId}/comments/${commentId}`);
  return data;
};

export const fetchArticleStats = async () => {
  const { data } = await api.get("/articles/stats/summary");
  return data;
};
