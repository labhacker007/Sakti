import api from "./client";

export const getMyPermissions = async () => {
  const { data } = await api.get("/users/my-permissions");
  return data;
};

export const getAvailableRoles = async () => {
  const { data } = await api.get("/users/available-roles");
  return data;
};

// Admin-only user management
export const listUsers = async () => {
  const { data } = await api.get("/users/");
  return data;
};

export const createUser = async (payload) => {
  const { data } = await api.post("/users/", payload);
  return data;
};

export const updateUser = async (userId, payload) => {
  const { data } = await api.patch(`/users/${userId}`, payload);
  return data;
};

export const deleteUser = async (userId) => {
  const { data } = await api.delete(`/users/${userId}`);
  return data;
};
