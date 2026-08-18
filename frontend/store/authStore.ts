"use client";

import { create } from "zustand";
import { persist } from "zustand/middleware";

import { apiFetch, logout as apiLogout, setUnauthorizedHandler } from "@/lib/http";
import { clearTokens, getAccessToken, setTokens } from "@/lib/auth-session";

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

export interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;
  login: (identifier: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  checkAuth: () => void;
  clearError: () => void;
}

export const useAuth = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      isAuthenticated: false,
      isLoading: false,
      error: null,

      login: async (identifier: string, password: string) => {
        set({ isLoading: true, error: null });
        try {
          const res = await apiFetch<{
            access_token: string;
            refresh_token: string;
            expires_in: number;
            user: User;
          }>("/auth/login", {
            method: "POST",
            body: { identifier, password },
          });

          if (!res.success || !res.data) {
            throw new Error(res.error || "Email ou mot de passe invalides");
          }

          const data = res.data;

          setTokens(data.access_token, data.refresh_token);

          const me = await apiFetch<User>("/auth/me");
          set({
            user: {
              ...data.user,
              permissions: me.success && me.data ? me.data.permissions : [],
            },
            isAuthenticated: true,
            isLoading: false,
          });
        } catch (err) {
          set({
            error:
              err instanceof Error
                ? err.message
                : "Erreur de connexion",
            isAuthenticated: false,
            isLoading: false,
          });
        }
      },

      logout: async () => {
        await apiLogout();
        set({ user: null, isAuthenticated: false, error: null });
      },

      checkAuth: () => {
        hydrate();
      },

      clearError: () => set({ error: null }),
    }),
    {
      name: "gestboulan-auth-storage",
      partialize: (state) => ({
        user: state.user,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
);

const hydrate = async () => {
  if (typeof window === "undefined") return;
  const token = getAccessToken();
  if (!token) {
    useAuth.setState({ user: null, isAuthenticated: false });
    return;
  }

  useAuth.setState({ isAuthenticated: true });

  const res = await apiFetch("/auth/me");
  if (res.success && res.data) {
    useAuth.setState({ user: res.data as User });
  } else {
    clearTokens();
    useAuth.setState({ user: null, isAuthenticated: false });
  }
};

setUnauthorizedHandler(() =>
  useAuth.setState({ user: null, isAuthenticated: false })
);
