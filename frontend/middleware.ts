import { NextResponse, type NextRequest } from "next/server";

/**
 * Middleware de protection des routes (correctif audit M8 — défense en profondeur, §23).
 *
 * LIMITATION CONNUE (documentée) :
 * L'app stocke le JWT dans `localStorage` (`frontend/lib/auth-session.ts`, clé "token"),
 * et NON dans un cookie. Le middleware s'exécute côté Edge (serveur) et ne peut PAS lire
 * le `localStorage`. Par conséquent, un appel direct par URL ne peut être bloqué de façon
 * fiable que si un cookie de session contenant le JWT est présent.
 *
 * Stratégie adoptée (sans casser l'auth existante) :
 *  - Si le cookie `token` est ABSENT  -> on laisse passer vers le garde client (`useRouteGuard`)
 *    qui reste la source de vérité fonctionnelle ; le backend reste lui-même protecteur (§23).
 *  - Si le cookie `token` est PRÉSENT ->
 *      * JWT illisible ou expiré        -> redirection /login (session périmée / après logout).
 *      * JWT valide mais permission route manquante (si le payload embarque `permissions`)
 *                                     -> redirection /dashboard.
 *
 * Pour FULL server-side enforcement, il faut miroiter le JWT dans un cookie (idéalement
 * httpOnly) depuis `authStore.login`/`setTokens` — suivi hors périmètre de cette PR (édition
 * interdite de authStore/auth-session). Le matcher ci-dessous utilise alors le cookie.
 */

const TOKEN_COOKIE = "token";
const LOGIN_URL = "/auth/login";

// Route -> permission requise (inspiré de Sidebar.tsx:42-68 et useRouteGuard).
const ROUTE_PERMISSIONS: ReadonlyArray<{ prefix: string; permission: string }> = [
  { prefix: "/dashboard", permission: "dashboard.read" },
  { prefix: "/references/products", permission: "product.read" },
  { prefix: "/references/raw-materials", permission: "raw_material.read" },
  { prefix: "/references/product-categories", permission: "product_category.read" },
  { prefix: "/references/raw-material-categories", permission: "raw_material_category.read" },
  { prefix: "/references/units", permission: "unit.read" },
  { prefix: "/purchases", permission: "purchase.read" },
  { prefix: "/stock", permission: "stock.read" },
  { prefix: "/recipes", permission: "recipe.read" },
  { prefix: "/production", permission: "production.read" },
  { prefix: "/traceability", permission: "traceability.read" },
  { prefix: "/quality", permission: "quality.read" },
  { prefix: "/sales", permission: "sales.read" },
  { prefix: "/billing", permission: "invoice.read" },
  { prefix: "/accounting", permission: "accounting.read" },
  { prefix: "/settings", permission: "settings.update" },
  { prefix: "/account", permission: "dashboard.read" },
];

function base64UrlDecode(input: string): string {
  const normalized = input.replace(/-/g, "+").replace(/_/g, "/");
  const padded = normalized.padEnd(
    normalized.length + ((4 - (normalized.length % 4)) % 4),
    "="
  );
  if (typeof atob === "function") {
    const binary = atob(padded);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
    return new TextDecoder().decode(bytes);
  }
  // Edge / Node fallback
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  return Buffer.from(padded, "base64").toString("utf-8");
}

function decodeJwtPayload(token: string): Record<string, unknown> | null {
  const parts = token.split(".");
  if (parts.length < 2) return null;
  try {
    return JSON.parse(base64UrlDecode(parts[1])) as Record<string, unknown>;
  } catch {
    return null;
  }
}

function isExpired(payload: Record<string, unknown>): boolean {
  const exp = payload.exp;
  return typeof exp === "number" && Date.now() / 1000 >= exp;
}

function permissionForPath(pathname: string): string | null {
  let best: { prefix: string; permission: string } | null = null;
  for (const entry of ROUTE_PERMISSIONS) {
    if (
      pathname === entry.prefix ||
      pathname.startsWith(`${entry.prefix}/`)
    ) {
      if (!best || entry.prefix.length > best.prefix.length) best = entry;
    }
  }
  return best ? best.permission : null;
}

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;

  const token = request.cookies.get(TOKEN_COOKIE)?.value;

  // Pas de cookie : on délègue au garde client (ne casse pas l'auth existante).
  if (!token) {
    return NextResponse.next();
  }

  const payload = decodeJwtPayload(token);
  if (!payload || isExpired(payload)) {
    const url = request.nextUrl.clone();
    url.pathname = LOGIN_URL;
    url.searchParams.set("reason", "session_expired");
    return NextResponse.redirect(url);
  }

  const required = permissionForPath(pathname);
  const permissions = payload.permissions;
  if (
    required &&
    Array.isArray(permissions) &&
    !permissions.includes(required)
  ) {
    const url = request.nextUrl.clone();
    url.pathname = "/dashboard";
    url.searchParams.set("reason", "forbidden");
    return NextResponse.redirect(url);
  }

  return NextResponse.next();
}

export const config = {
  // Toutes les routes sauf : api (backend gère), _next/static, _next/image,
  // favicon, et tout sous /auth (login, forgot, reset) + la racine /.
  matcher: ["/((?!api|_next/static|_next/image|favicon.ico|auth|^/?$).*)"],
};
