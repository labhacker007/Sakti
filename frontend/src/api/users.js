import api from "./client";

export const getMyPermissions = async () => {
  const { data } = await api.get("/users/my-permissions");
  return data;
};

export const getAvailableRoles = async () => {
  const { data } = await api.get("/users/available-roles");
  return data;
};
