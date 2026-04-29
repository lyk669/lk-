import axios from "axios";

const client = axios.create({
  baseURL: "http://127.0.0.1:5000/api",
  timeout: 10000,
});

export const API_ORIGIN = "http://127.0.0.1:5000";

export function toAbsoluteUrl(path) {
  if (!path) return "";
  if (path.startsWith("http://") || path.startsWith("https://")) return path;
  return `${API_ORIGIN}${path}`;
}

client.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

client.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error?.response?.status;
    // token 过期/无效时自动清理并跳回登录，避免页面反复“加载失败”
    if (status === 401 || status === 422) {
      localStorage.removeItem("token");
      localStorage.removeItem("user");
      if (window.location.pathname !== "/login") {
        window.location.href = "/login";
      }
    }
    return Promise.reject(error);
  }
);

export default client;
