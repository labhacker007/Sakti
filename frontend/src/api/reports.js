import api from "./client";

export const createReport = async (payload) => {
  const { data } = await api.post("/reports/", payload);
  return data;
};

export const listReports = async (params = {}) => {
  const { data } = await api.get("/reports/", { params });
  return data;
};

export const getReport = async (reportId) => {
  const { data } = await api.get(`/reports/${reportId}`);
  return data;
};

export const updateReport = async (reportId, payload) => {
  const { data } = await api.patch(`/reports/${reportId}`, payload);
  return data;
};

export const publishReport = async (reportId, payload = {}) => {
  const { data } = await api.post(`/reports/${reportId}/publish`, payload);
  return data;
};

export const shareReport = async (reportId, emails) => {
  const { data } = await api.post(`/reports/${reportId}/share`, { emails });
  return data;
};

export const deleteReport = async (reportId) => {
  const { data } = await api.delete(`/reports/${reportId}`);
  return data;
};

export const autoGenerateReport = async (payload) => {
  const { data } = await api.post("/reports/generate/auto", payload);
  return data;
};

export const exportReportPdf = async (reportId) => {
  const { data } = await api.get(`/reports/${reportId}/export/pdf`, { responseType: "blob" });
  return data;
};

export const exportReportHtml = async (reportId) => {
  const { data } = await api.get(`/reports/${reportId}/export/html`);
  return data;
};

export const exportReportCsv = async (reportId) => {
  const { data } = await api.get(`/reports/${reportId}/export/csv`, { responseType: "blob" });
  return data;
};

