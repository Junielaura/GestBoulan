// Service API client for the GestBoulan frontend
// Utilise fetch directement avec gestion des tokens d'authentification

export interface ApiResponse<T> {
  success: boolean;
  data?: T;
  error?: string;
}

/**
 * Effectue une requête GET vers l'API
 */
export const get = async <T>(endpoint: string): Promise<ApiResponse<T>> => {
  const token = localStorage.getItem("token");
  const headers: HeadersInit = {
    "Content-Type": "application/json",
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`/api/v1${endpoint}`, { headers });
  const data = await response.json();

  if (!response.ok) {
    return {
      success: false,
      error: data.message || `Erreur ${response.status}`,
    };
  }

  return {
    success: true,
    data: data.data || data,
  };
};

/**
 * Effectue une requête POST vers l'API
 */
export const post = async <T, R>(endpoint: string, body: T): Promise<ApiResponse<R>> => {
  const token = localStorage.getItem("token");
  const headers: HeadersInit = {
    "Content-Type": "application/json",
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`/api/v1${endpoint}`, {
    method: "POST",
    headers,
    body: JSON.stringify(body),
  });
  const data = await response.json();

  if (!response.ok) {
    return {
      success: false,
      error: data.message || `Erreur ${response.status}`,
    };
  }

  return {
    success: true,
    data: data.data || data,
  };
};

/**
 * Effectue une requête PUT vers l'API
 */
export const put = async <T, R>(endpoint: string, body: T): Promise<ApiResponse<R>> => {
  const token = localStorage.getItem("token");
  const headers: HeadersInit = {
    "Content-Type": "application/json",
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`/api/v1${endpoint}`, {
    method: "PUT",
    headers,
    body: JSON.stringify(body),
  });
  const data = await response.json();

  if (!response.ok) {
    return {
      success: false,
      error: data.message || `Erreur ${response.status}`,
    };
  }

  return {
    success: true,
    data: data.data || data,
  };
};

/**
 * Effectue une requête DELETE vers l'API
 */
export const remove = async <R>(endpoint: string): Promise<ApiResponse<R>> => {
  const token = localStorage.getItem("token");
  const headers: HeadersInit = {
    "Content-Type": "application/json",
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`/api/v1${endpoint}`, {
    method: "DELETE",
    headers,
  });
  const data = await response.json();

  if (!response.ok) {
    return {
      success: false,
      error: data.message || `Erreur ${response.status}`,
    };
  }

  return {
    success: true,
    data: data.data || data,
  };
};

/**
 * Vérifie si l'utilisateur est authentifié
 */
export const isAuthenticated = (): boolean => {
  return !!localStorage.getItem("token");
};

/**
 * Obtient le token d'authentification
 */
export const getToken = (): string | null => {
  return localStorage.getItem("token");
};

/**
 * Définit le token d'authentification
 */
export const setToken = (token: string | null): void => {
  if (typeof window !== "undefined") {
    if (token) {
      localStorage.setItem("token", token);
    } else {
      localStorage.removeItem("token");
    }
  }
};
