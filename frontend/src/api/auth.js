import api from "./client";

export const login = async (email, password, otp) => {
  const { data } = await api.post("/auth/login", { email, password, otp });
  return data;
};

export const logout = async (refreshToken) => {
  const { data } = await api.post("/auth/logout", { refresh_token: refreshToken });
  return data;
};

export const me = async () => {
  const { data } = await api.get("/auth/me");
  return data;
};

export const switchRole = async (targetRole, refreshToken) => {
  const { data } = await api.post("/auth/switch-role", {
    target_role: targetRole,
    refresh_token: refreshToken
  });
  return data;
};

export const restoreRole = async (refreshToken) => {
  const { data } = await api.post("/auth/restore-role", {
    target_role: "ADMIN",
    refresh_token: refreshToken
  });
  return data;
};
