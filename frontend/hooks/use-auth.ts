"use client";

import { useState } from "react";

import { useAuth } from "@/store/authStore";
import { authApi } from "@/services/api/authApi";

export interface LoginCredentials {
  identifier: string;
  password: string;
}

export function useLogin() {
  const { login, error, isLoading, isAuthenticated } = useAuth();

  const mutate = async (data: LoginCredentials) => {
    await login(data.identifier, data.password);
    return { success: !error };
  };

  return {
    mutate,
    isPending: isLoading,
    isError: !!error,
    error,
    isAuthenticated,
  };
}

export function useForgotPassword() {
  const [isPending, setIsPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [resetToken, setResetToken] = useState<string | null>(null);

  const mutate = async (email: string) => {
    setIsPending(true);
    setError(null);
    setResetToken(null);
    try {
      const token = await authApi.forgotPassword(email);
      setResetToken(token ?? null);
      return { success: true };
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur lors de la demande");
      return { success: false };
    } finally {
      setIsPending(false);
    }
  };

  return { mutate, isPending, isError: !!error, error, resetToken };
}

export function useResetPassword() {
  const [isPending, setIsPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const mutate = async ({ token, password }: { token: string; password: string }) => {
    setIsPending(true);
    setError(null);
    try {
      await authApi.resetPassword(token, password);
      return { success: true };
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur lors de la réinitialisation");
      return { success: false };
    } finally {
      setIsPending(false);
    }
  };

  return { mutate, isPending, isError: !!error, error };
}
