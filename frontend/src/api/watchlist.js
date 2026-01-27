import api from "./client";

export const fetchWatchlist = async () => {
  const { data } = await api.get("/watchlist/");
  return data;
};

export const addWatchlistKeyword = async (keyword) => {
  const { data } = await api.post("/watchlist/", { keyword });
  return data;
};

export const toggleWatchlistKeyword = async (id, isActive) => {
  const { data } = await api.patch(`/watchlist/${id}`, { is_active: isActive });
  return data;
};

export const deleteWatchlistKeyword = async (id) => {
  const { data } = await api.delete(`/watchlist/${id}`);
  return data;
};

export const refreshWatchlistScan = async () => {
  const { data } = await api.post("/watchlist/refresh");
  return data;
};
