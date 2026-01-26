import { create } from "zustand";

export const useArticleStore = create((set) => ({
  articles: [],
  selectedArticle: null,
  loading: false,
  total: 0,

  setArticles: (articles, total) => set({ articles, total }),
  setSelectedArticle: (article) => set({ selectedArticle: article })
}));
