import { create } from "zustand";

export const useAuthStore = create((set) => ({
  user: null,
  accessToken: null,
  refreshToken: null,
  isAdmin: false,
  isImpersonating: false,
  assumedRole: null,
  originalRole: null,

  setAuth: (user, accessToken, refreshToken) =>
    set({
      user,
      accessToken,
      refreshToken,
      isAdmin: user?.role === "ADMIN"
    }),
  setTokens: (accessToken, refreshToken) => set({ accessToken, refreshToken }),
  logout: () => set({ user: null, accessToken: null, refreshToken: null }),
  switchRole: (token, assumedRole, originalRole) =>
    set({
      accessToken: token,
      assumedRole,
      originalRole,
      isImpersonating: true
    }),
  restoreRole: (token, originalRole) =>
    set({
      accessToken: token,
      assumedRole: null,
      originalRole,
      isImpersonating: false
    })
}));
