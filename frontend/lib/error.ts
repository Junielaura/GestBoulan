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

/**
 * Extrait un message lisible depuis une erreur RTK Query (FetchBaseQueryError)
 * ou une `Error` classique. Renvoie le message métier du backend si présent
 * (`data.error.message` / `data.error.code`), sinon un libellé générique.
 */
export const extractApiError = (err: unknown): string => {
  if (!err) return "Erreur lors de l'opération";
  if (err instanceof Error) return err.message;
  if (typeof err !== "object") return String(err);
  const e = err as {
    status?: number | string;
    data?: {
      error?: { code?: string; message?: string };
      message?: string;
    };
  };
  const data = e.data;
  if (data?.error?.message) return data.error.message;
  if (data?.error?.code) return data.error.code;
  if (data?.message) return data.message;
  if (typeof e.status === "number" || typeof e.status === "string") {
    return `Erreur ${e.status}`;
  }
  return "Erreur lors de l'opération";
};