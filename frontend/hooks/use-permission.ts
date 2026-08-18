"use client";

import { useAuth } from "@/store/authStore";

/**
 * Vérifie si l'utilisateur connecté dispose d'une permission (via le store auth).
 * Le masquage frontend est un confort UX ; la vérification réelle est côté backend.
 */
export function usePermission(permission?: string): boolean {
  const { user } = useAuth();
  if (!permission) return true;
  return !!user?.permissions?.includes(permission);
}
