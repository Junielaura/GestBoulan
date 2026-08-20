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

/**
 * Vérifie plusieurs permissions d'un coup. Retourne un objet { [perm]: boolean }.
 * Utile pour éviter d'appeler usePermission dans des boucles/map.
 */
export function usePermissions(permissions: (string | undefined)[]): Record<string, boolean> {
  const { user } = useAuth();
  const userPerms = new Set(user?.permissions ?? []);
  const result: Record<string, boolean> = {};
  for (const p of permissions) {
    if (p) result[p] = userPerms.has(p);
  }
  return result;
}