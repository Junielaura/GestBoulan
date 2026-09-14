import { apiFetch } from "./http";

export const apiClient = {
  get: (url: string, params?: any) => apiFetch(url, {method: "GET", params}),
  post: (url: string, data?: any) => apiFetch(url, {method: "POST", body: data}),
  put: (url: string, data?: any) => apiFetch(url, {method: "PUT", body: data}),
  delete: (url: string) => apiFetch(url, {method: "DELETE"}),
};
