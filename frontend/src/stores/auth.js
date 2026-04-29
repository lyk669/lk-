import { defineStore } from "pinia";
import client from "../api/client";

export const useAuthStore = defineStore("auth", {
  state: () => ({
    user: JSON.parse(localStorage.getItem("user") || "null"),
    token: localStorage.getItem("token") || "",
    libraries: JSON.parse(localStorage.getItem("libraries") || "[]"),
    currentLibraryId: Number(localStorage.getItem("currentLibraryId") || 0) || 0,
  }),
  getters: {
    isAdmin: (state) => state.user?.role === "admin",
    isLoggedIn: (state) => Boolean(state.token),
    currentLibrary: (state) =>
      state.libraries?.find((x) => x.id === state.currentLibraryId) || null,
  },
  actions: {
    async login(payload) {
      const { data } = await client.post("/auth/login", payload);
      this.token = data.token;
      this.user = data.user;
      localStorage.setItem("token", data.token);
      localStorage.setItem("user", JSON.stringify(data.user));
    },
    logout() {
      this.user = null;
      this.token = "";
      this.libraries = [];
      this.currentLibraryId = 0;
      localStorage.removeItem("token");
      localStorage.removeItem("user");
      localStorage.removeItem("libraries");
      localStorage.removeItem("currentLibraryId");
    },
    async refreshProfile() {
      if (!this.token) return;
      const { data } = await client.get("/auth/me");
      this.user = data;
      localStorage.setItem("user", JSON.stringify(data));
    },
    async loadLibraries() {
      if (!this.token) return;
      const { data } = await client.get("/libraries");
      this.libraries = data;
      localStorage.setItem("libraries", JSON.stringify(data));
    },
    async initLibraryContext() {
      if (!this.token) return;
      await this.loadLibraries();
      if (!this.isAdmin && this.user?.library_id) {
        const own = this.libraries?.find((x) => x.id === this.user.library_id);
        if (own) {
          this.currentLibraryId = own.id;
          localStorage.setItem("currentLibraryId", String(own.id));
          return;
        }
      }
      // 如果已经选择过且该馆区仍然存在，则保持用户选择，不要每次路由切换都重置
      const hasSelected =
        this.currentLibraryId &&
        this.libraries?.some((x) => x.id === this.currentLibraryId);
      if (hasSelected) {
        localStorage.setItem("currentLibraryId", String(this.currentLibraryId));
        return;
      }
      // 默认选主图书馆；没有主馆则选第一条
      let main = null;
      try {
        const { data } = await client.get("/libraries/main");
        main = data;
      } catch {
        main = this.libraries?.find((x) => x.is_main) || null;
      }
      const fallback = main || this.libraries?.[0] || null;
      if (!fallback) return;
      this.currentLibraryId = fallback.id;
      localStorage.setItem("currentLibraryId", String(fallback.id));
    },
    setCurrentLibrary(id) {
      if (!this.isAdmin && this.user?.library_id && id !== this.user.library_id) {
        this.currentLibraryId = this.user.library_id;
        localStorage.setItem("currentLibraryId", String(this.user.library_id));
        return;
      }
      this.currentLibraryId = id;
      localStorage.setItem("currentLibraryId", String(id));
    },
  },
});
