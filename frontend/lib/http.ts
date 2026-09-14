import { clearTokens, getAccessToken, getRefreshToken, hasAccessToken, setTokens } from "@/lib/auth-session";

export interface ApiResponse<T> {
  success: boolean;
  data?: T | null;
  error?: string;
  code?: string;
  status?: number;
}

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  limit: number;
}

const API_BASE = "/api";

const AUTH_ENDPOINTS = new Set(["/auth/login", "/auth/refresh", "/auth/logout"]);

let isRefreshing = false;
let pendingQueue: Array<() => void> = [];

function flushQueue(): void {
  pendingQueue.forEach((cb) => cb());
  pendingQueue = [];
}

export interface ApiOptions extends Omit<RequestInit, "body" | "headers"> {
  body?: unknown;
  headers?: HeadersInit;
  params?: Record<string, unknown>;
}

function unwrapPayload(payload: Record<string, unknown> | unknown[] | null): unknown {
  if (payload && typeof payload === "object" && !Array.isArray(payload)) {
    const record = payload as Record<string, unknown>;
    if (Array.isArray(record.items)) {
      return record.items;
    }
    if (record.data !== undefined) {
      return record.data;
    }
  }
  return payload;
}

export async function apiFetch<T = unknown>(
  endpoint: string,
  options: ApiOptions = {}
): Promise<ApiResponse<T>> {
  const attempt = async (token: string | null): Promise<ApiResponse<T>> => {
    const { body, headers: optHeaders, params, ...rest } = options;
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
      ...(optHeaders as Record<string, string> | undefined),
    };
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }

    let url = `${API_BASE}${endpoint}`;
    if (params) {
      const searchParams = new URLSearchParams(
        Object.entries(params).filter(([, v]) => v !== undefined && v !== null) as [string, string][]
      );
      url += `?${searchParams.toString()}`;
    }

    const init: RequestInit = { ...rest, method: rest.method ?? "GET", headers };
    if (body !== undefined && body !== null) {
      init.body = typeof body === "string" ? body : JSON.stringify(body);
    }

    const response = await fetch(url, init);

    let data: Record<string, unknown> | unknown[] | null = null;
    try {
      data = await response.json();
    } catch {
      data = null;
    }

    if (!response.ok) {
      const record = data && typeof data === "object" && !Array.isArray(data) ? (data as Record<string, unknown>) : {};
      const rawError = record.error;
      let message = `Erreur ${response.status}`;
      let code: string | undefined;
      if (typeof record.message === "string") {
        message = record.message;
      } else if (typeof record.msg === "string") {
        message = record.msg;
      } else if (typeof rawError === "string") {
        message = rawError;
      } else if (rawError && typeof rawError === "object") {
        const errObj = rawError as Record<string, unknown>;
        if (typeof errObj.message === "string") message = errObj.message;
        else if (typeof errObj.code === "string") message = errObj.code;
        if (typeof errObj.code === "string") code = errObj.code;
      }
      return {
        success: false,
        status: response.status,
        data: null,
        error: message,
        code,
      };
    }

    return {
      success: true,
      data: unwrapPayload(data) as T,
    };
  };

  let result = await attempt(getAccessToken());

  if (!result.success && result.status === 401 && !AUTH_ENDPOINTS.has(endpoint)) {
    const refresh = getRefreshToken();
    if (!refresh) {
      clearTokens();
      fireUnauthorized();
      return result;
    }

    if (!isRefreshing) {
      isRefreshing = true;
      const refreshResult = await doRefresh(refresh);
      isRefreshing = false;
      flushQueue();

      if (refreshResult) {
        result = await attempt(getAccessToken());
      } else {
        clearTokens();
        fireUnauthorized();
      }
    } else {
      await new Promise<void>((resolve) => pendingQueue.push(resolve));
      result = await attempt(getAccessToken());
    }
  }

  return result;
}

export async function apiFetchRaw<T = unknown>(
  endpoint: string,
  options: ApiOptions = {}
): Promise<ApiResponse<T>> {
  const attempt = async (token: string | null): Promise<ApiResponse<T>> => {
    const { body, headers: optHeaders, params, ...rest } = options;
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
      ...(optHeaders as Record<string, string> | undefined),
    };
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }

    let url = `${API_BASE}${endpoint}`;
    if (params) {
      const searchParams = new URLSearchParams(
        Object.entries(params).filter(([, v]) => v !== undefined && v !== null) as [string, string][]
      );
      url += `?${searchParams.toString()}`;
    }

    const init: RequestInit = { ...rest, method: rest.method ?? "GET", headers };
    if (body !== undefined && body !== null) {
      init.body = typeof body === "string" ? body : JSON.stringify(body);
    }

    const response = await fetch(url, init);

    let data: Record<string, unknown> | unknown[] | null = null;
    try {
      data = await response.json();
    } catch {
      data = null;
    }

    if (!response.ok) {
      const record = data && typeof data === "object" && !Array.isArray(data) ? (data as Record<string, unknown>) : {};
      const rawError = record.error;
      let message = `Erreur ${response.status}`;
      let code: string | undefined;
      if (typeof record.message === "string") {
        message = record.message;
      } else if (typeof record.msg === "string") {
        message = record.msg;
      } else if (typeof rawError === "string") {
        message = rawError;
      } else if (rawError && typeof rawError === "object") {
        const errObj = rawError as Record<string, unknown>;
        if (typeof errObj.message === "string") message = errObj.message;
        else if (typeof errObj.code === "string") message = errObj.code;
        if (typeof errObj.code === "string") code = errObj.code;
      }
      return {
        success: false,
        status: response.status,
        data: null,
        error: message,
        code,
      };
    }

    return {
      success: true,
      data: data as T,
    };
  };

  let result = await attempt(getAccessToken());

  if (!result.success && result.status === 401 && !AUTH_ENDPOINTS.has(endpoint)) {
    const refresh = getRefreshToken();
    if (!refresh) {
      clearTokens();
      fireUnauthorized();
      return result;
    }

    if (!isRefreshing) {
      isRefreshing = true;
      const refreshResult = await doRefresh(refresh);
      isRefreshing = false;
      flushQueue();

      if (refreshResult) {
        result = await attempt(getAccessToken());
      } else {
        clearTokens();
        fireUnauthorized();
      }
    } else {
      await new Promise<void>((resolve) => pendingQueue.push(resolve));
      result = await attempt(getAccessToken());
    }
  }

  return result;
}

async function doRefresh(refresh: string): Promise<boolean> {
  try {
    const response = await fetch(`${API_BASE}/auth/refresh`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${refresh}`,
      },
    });
    if (!response.ok) return false;
    const data: { access_token?: string } = await response.json();
    if (!data.access_token) return false;
    setTokens(data.access_token, refresh);
    return true;
  } catch {
    return false;
  }
}

let unauthorizedHandler: (() => void) | null = null;

export const setUnauthorizedHandler = (handler: (() => void) | null): void => {
  unauthorizedHandler = handler;
};

export const fireUnauthorized = (): void => {
  unauthorizedHandler?.();
};

export const isAuthenticated = (): boolean => hasAccessToken();

export const logout = async (): Promise<void> => {
  const refresh = getRefreshToken();
  try {
    await fetch(`${API_BASE}/auth/logout`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${refresh ?? ""}`,
      },
    });
  } catch {
    // ignore network errors on logout
  }
  clearTokens();
  fireUnauthorized();
};
