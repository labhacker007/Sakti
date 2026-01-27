import { create } from "zustand";

const loadStored = () => ({
  accessToken: window.localStorage.getItem("accessToken"),
  refreshToken: window.localStorage.getItem("refreshToken")
});

export const useAuthStore = create((set, get) => ({
  user: null,
  permissions: null,
  ...loadStored(),

  isAdmin: false,
  isImpersonating: false,
  assumedRole: null,
  originalRole: null,

  setAuth: (user, accessToken, refreshToken) => {
    window.localStorage.setItem("accessToken", accessToken);
    window.localStorage.setItem("refreshToken", refreshToken);
    set({
      user,
      accessToken,
      refreshToken,
      isAdmin: user?.role === "ADMIN"
    });
  },

  setTokens: (accessToken, refreshToken) => {
    if (accessToken) window.localStorage.setItem("accessToken", accessToken);
    if (refreshToken) window.localStorage.setItem("refreshToken", refreshToken);
    set({ accessToken, refreshToken: refreshToken || get().refreshToken });
  },

  setPermissions: (permissions) => set({ permissions }),

  logout: () => {
    window.localStorage.removeItem("accessToken");
    window.localStorage.removeItem("refreshToken");
    set({
      user: null,
      permissions: null,
      accessToken: null,
      refreshToken: null,
      isAdmin: false,
      isImpersonating: false,
      assumedRole: null,
      originalRole: null
    });
  },

  switchRole: (token, assumedRole, originalRole) => {
    window.localStorage.setItem("accessToken", token);
    set({
      accessToken: token,
      assumedRole,
      originalRole,
      isImpersonating: true
    });
  },

  restoreRole: (token) => {
    window.localStorage.setItem("accessToken", token);
    set({
      accessToken: token,
      assumedRole: null,
      originalRole: null,
      isImpersonating: false
    });
  }
}));
