import api from "./client";

export const fetchAnalyticsDashboard = async (params = {}) => {
  const { data } = await api.get("/analytics/dashboard", { params });
  return data;
};

