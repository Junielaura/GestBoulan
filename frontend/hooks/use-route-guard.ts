"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/store/authStore";

interface UseRouteGuardOptions {
  permission?: string;
}

export function useRouteGuard({ permission }: UseRouteGuardOptions = {}) {
  const router = useRouter();
  const { isAuthenticated, user } = useAuth();

  const allowed =
    isAuthenticated && (!permission || user?.permissions?.includes(permission));

  useEffect(() => {
    if (!isAuthenticated) {
      router.replace("/auth/login");
      return;
    }
    if (permission && !user?.permissions?.includes(permission)) {
      router.replace("/dashboard");
    }
  }, [isAuthenticated, permission, user?.permissions, router]);

  return { allowed, user, isAuthenticated };
}