// HTTP client helper for API calls
// Utilise fetch directement depuis le frontend

export interface ApiResponse<T> {
  success: boolean;
  data?: T;
  error?: string;
}

/**
 * Effectue une requête API avec gestion d'erreur et token d'authentification
 */
export async function apiFetch(
  endpoint: string,
  options: RequestInit = {}
): Promise<ApiResponse<any>> {
  const token = typeof window !== "undefined" 
    ? localStorage.getItem("token") 
    : null;

  const headers = {
    "Content-Type": "application/json",
    ...(token && { Authorization: `Bearer ${token}` }),
    ...options.headers,
  };

  const response = await fetch(`/api/v1${endpoint}`, {
    ...options,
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
}

/**
 * Vérifie si l'utilisateur est authentifié
 */
export const isAuthenticated = (): boolean => {
  if (typeof window === "undefined") return false;
  return !!localStorage.getItem("token");
};

/**
 * Obtient le token d'authentification
 */
export const getToken = (): string | null => {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("token");
};

/**
 * Déconnecte l'utilisateur
 */
export const logout = async (): Promise<void> => {
  const token = getToken();
  if (token) {
    await fetch("/api/v1/auth/logout", {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
    });
  }
  localStorage.removeItem("token");
};
