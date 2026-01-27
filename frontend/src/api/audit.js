import api from "./client";

export async function getAuditStats() {
  const { data } = await api.get("/audit/stats");
  return data;
}

export async function getAuditActions() {
  const { data } = await api.get("/audit/actions");
  return data.actions || [];
}

export async function getAuditUsers() {
  const { data } = await api.get("/audit/users");
  return data.users || [];
}

export async function getAuditLogs(params) {
  const { data } = await api.get("/audit/logs", { params });
  return data;
}

export async function getAuditLogDetail(id) {
  const { data } = await api.get(`/audit/logs/${id}`);
  return data.log;
}

export async function exportAuditLogs(params) {
  return api.get("/audit/logs/export", { params, responseType: "blob" });
}

