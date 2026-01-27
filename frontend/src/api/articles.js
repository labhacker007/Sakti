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

export const fetchArticleStats = async () => {
  const { data } = await api.get("/articles/stats/summary");
  return data;
};
