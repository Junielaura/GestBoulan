import { useEffect } from "react";
import { usePathname } from "next/navigation";

export const useErrorBoundary = (error: Error | undefined) => {
  const pathname = usePathname();

  useEffect(() => {
    if (error) {
      console.error("Frontend Error:", error, pathname);
    }
  }, [error, pathname]);
};

export default useErrorBoundary;

/**
 * Détecte un conflit de version (409 STALE_VERSION) renvoyé par le backend.
 * RTK Query enveloppe l'erreur dans un `FetchBaseQueryError` ; on inspecte
 * à la fois le `status` et le corps de réponse.
 */
export const isConflictError = (err: unknown): boolean => {
  if (!err || typeof err !== "object") return false;
  const e = err as { status?: number | string; data?: { error?: { code?: string } } };
  const status = e.status;
  const code = e.data?.error?.code;
  return status === 409 || code === "STALE_VERSION" || code === "CONFLICT";
};