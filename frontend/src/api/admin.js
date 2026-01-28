import api from "./client";

export const fetchAdminSettings = async () => {
  const { data } = await api.get("/admin/settings");
  return data;
};

export const fetchAdminStats = async () => {
  const { data } = await api.get("/admin/stats");
  return data;
};

export const fetchGenaiStatus = async () => {
  const { data } = await api.get("/admin/genai/status");
  return data;
};

export const fetchGenaiModels = async () => {
  const { data } = await api.get("/admin/genai/models");
  return data;
};

export const testGenai = async (payload) => {
  const { data } = await api.post("/admin/genai/test", payload);
  return data;
};

export const fetchRbacMatrix = async () => {
  const { data } = await api.get("/admin/rbac/matrix");
  return data;
};

