import api from "./client";

export const fetchSources = async () => {
  const { data } = await api.get("/sources/");
  return data;
};

export const createSource = async (payload) => {
  const { data } = await api.post("/sources/", payload);
  return data;
};

export const updateSource = async (sourceId, payload) => {
  const { data } = await api.patch(`/sources/${sourceId}`, payload);
  return data;
};

export const ingestSource = async (sourceId) => {
  const { data } = await api.post(`/sources/${sourceId}/ingest`);
  return data;
};

export const ingestAllSources = async () => {
  const { data } = await api.post("/sources/ingest-all");
  return data;
};

export const fetchSourceStats = async () => {
  const { data } = await api.get("/sources/stats/summary");
  return data;
};

export const seedRecommendedSources = async () => {
  const { data } = await api.post("/sources/seed/recommended");
  return data;
};
