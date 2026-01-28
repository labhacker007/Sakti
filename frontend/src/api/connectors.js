import api from "./client";

export const listConnectors = async (params = {}) => {
  const { data } = await api.get("/connectors/", { params });
  return data;
};

export const getConnector = async (connectorId) => {
  const { data } = await api.get(`/connectors/${connectorId}`);
  return data;
};

export const createConnector = async (payload) => {
  const { data } = await api.post("/connectors/", payload);
  return data;
};

export const updateConnector = async (connectorId, payload) => {
  const { data } = await api.patch(`/connectors/${connectorId}`, payload);
  return data;
};

export const deleteConnector = async (connectorId) => {
  const { data } = await api.delete(`/connectors/${connectorId}`);
  return data;
};

export const testConnector = async (connectorId) => {
  const { data } = await api.post(`/connectors/${connectorId}/test`);
  return data;
};

