import api from "./client";

export const previewHuntQuery = async (articleId, platform) => {
  const { data } = await api.post("/hunts/preview-query", { article_id: articleId, platform });
  return data;
};

export const generateHunt = async (articleId, platform, initiatedByType = "USER") => {
  const { data } = await api.post("/hunts/generate", {
    article_id: articleId,
    platform,
    initiated_by_type: initiatedByType
  });
  return data;
};

export const listHunts = async (params = {}) => {
  const { data } = await api.get("/hunts/", { params });
  return data;
};

export const getHunt = async (huntId) => {
  const { data } = await api.get(`/hunts/${huntId}`);
  return data;
};

export const updateHunt = async (huntId, payload) => {
  const { data } = await api.patch(`/hunts/${huntId}`, payload);
  return data;
};

export const deleteHunt = async (huntId) => {
  const { data } = await api.delete(`/hunts/${huntId}`);
  return data;
};

export const executeHunt = async (huntId) => {
  const { data } = await api.post(`/hunts/${huntId}/execute`);
  return data;
};

export const listHuntExecutions = async (huntId, params = {}) => {
  const { data } = await api.get(`/hunts/${huntId}/executions`, { params });
  return data;
};

export const batchGenerateHunts = async (articleIds, platforms, extractIntelligence = true) => {
  const { data } = await api.post("/hunts/batch", {
    article_ids: articleIds,
    platforms,
    extract_intelligence: extractIntelligence
  });
  return data;
};

export const huntStats = async () => {
  const { data } = await api.get("/hunts/stats");
  return data;
};

export const getArticlesReadyForHunting = async (params = {}) => {
  const { data } = await api.get("/hunts/articles/reviewed", { params });
  return data;
};

