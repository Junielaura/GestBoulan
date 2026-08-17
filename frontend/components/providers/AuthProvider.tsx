"use client";

import { useEffect } from "react";
import { useAuth } from "@/store/authStore";

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const checkAuth = useAuth((s) => s.checkAuth);

  useEffect(() => {
    checkAuth();
  }, [checkAuth]);

  return <>{children}</>;
}
