import { apiFetch } from "@/lib/http";

export interface LoginRequest {
  identifier: string;
  password: string;
}

export interface LoginResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: {
    id: number;
    username: string;
    email: string;
    full_name: string;
    is_active: boolean;
    roles: string[];
  };
  permissions: string[];
}

export interface User {
  id: number;
  username: string;
  email: string;
  full_name: string;
  is_active: boolean;
  roles: string[];
  permissions: string[];
  last_login_at: string | null;
  created_at: string | null;
}

export const authApi = {
  login: async (identifier: string, password: string): Promise<LoginResponse> => {
    const res = await apiFetch<LoginResponse>("/auth/login", {
      method: "POST",
      body: { identifier, password },
    });
    if (!res.success || !res.data) {
      throw new Error(res.error || "Échec de la connexion");
    }
    return res.data;
  },

  logout: async (): Promise<void> => {
    await apiFetch("/auth/logout", { method: "POST" });
  },

  me: async (): Promise<User> => {
    const res = await apiFetch<User>("/auth/me");
    if (!res.success || !res.data) {
      throw new Error(res.error || "Erreur lors de la récupération des informations");
    }
    return res.data;
  },

  changePassword: async (currentPassword: string, newPassword: string): Promise<void> => {
    const res = await apiFetch("/auth/change-password", {
      method: "POST",
      body: { current_password: currentPassword, new_password: newPassword },
    });
    if (!res.success) {
      throw new Error(res.error || "Erreur lors du changement de mot de passe");
    }
  },

  forgotPassword: async (email: string): Promise<string | undefined> => {
    const res = await apiFetch("/auth/forgot-password", {
      method: "POST",
      body: { email },
    });
    if (!res.success) {
      throw new Error(res.error || "Erreur lors de la demande de réinitialisation");
    }
    return (res.data as { reset_token?: string } | undefined)?.reset_token;
  },

  resetPassword: async (token: string, newPassword: string): Promise<void> => {
    const res = await apiFetch("/auth/reset-password", {
      method: "POST",
      body: { token, new_password: newPassword },
    });
    if (!res.success) {
      throw new Error(res.error || "Erreur lors de la réinitialisation du mot de passe");
    }
  },
};
