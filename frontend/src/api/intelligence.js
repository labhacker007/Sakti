import api from "./client";

export const fetchIntelligenceSummary = async () => {
  const { data } = await api.get("/articles/intelligence/summary");
  return data;
};

export const fetchIntelligence = async (params = {}) => {
  const { data } = await api.get("/articles/intelligence/list", { params });
  return data;
};

export const reviewIntelligenceItem = async (intelId, payload) => {
  const { data } = await api.post(`/articles/intelligence/${intelId}/review`, payload);
  return data;
};

export const batchReviewIntelligence = async (intelIds, payload) => {
  const { data } = await api.post("/articles/intelligence/batch-review", { intel_ids: intelIds, ...payload });
  return data;
};

export const deleteIntelligenceItem = async (intelId) => {
  const { data } = await api.delete(`/articles/intelligence/${intelId}`);
  return data;
};

