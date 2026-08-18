// Session d'authentification côté frontend
// Utilise localStorage directement (pas de Zustand pour éviter les soucis de types)

export interface User {
  id: string;
  username: string;
  email: string;
  role: string;
  permissions: string[];
}

export interface LoginResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

/**
 * Connecte l'utilisateur
 * @param identifier Nom d'utilisateur ou email
 * @param password Mot de passe
 * @returns Objet utilisateur et tokens JWT
 */
export const login = async (identifier: string, password: string): Promise<LoginResponse> => {
  const response = await fetch("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ identifier, password }),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData?.error?.message || errorData?.message || "Email ou mot de passe invalides");
  }

  const data: LoginResponse = await response.json();
  localStorage.setItem("token", data.access_token);
  return data;
};

/**
 * Déconnecte l'utilisateur
 */
export const logout = async (): Promise<void> => {
  await fetch("/api/auth/logout", {
    method: "POST",
    headers: { Authorization: `Bearer ${localStorage.getItem("token")}` },
  });
  localStorage.removeItem("token");
};

/**
 * Récupère les informations de l'utilisateur connecté
 */
export const getCurrentUser = (): User | null => {
  const userStr = localStorage.getItem("user");
  if (!userStr) return null;
  
  try {
    return JSON.parse(userStr);
  } catch {
    return null;
  }
};

/**
 * Définit l'utilisateur connecté dans le localStorage
 */
export const setCurrentUser = (user: User, token: string): void => {
  localStorage.setItem("token", token);
  localStorage.setItem("user", JSON.stringify(user));
};

/**
 * Vérifie si l'utilisateur est authentifié
 */
export const isAuthenticated = (): boolean => {
  return !!localStorage.getItem("token") && !!localStorage.getItem("user");
};
