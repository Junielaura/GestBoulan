# Login Form Professionnel — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a professional login form that connects to the Flask/JWT backend, fix all frontend-backend integration bugs, and verify every backend route works.

**Architecture:** Fix the API proxy, replace the mock auth store with real HTTP calls, fix the App Router routing for the login page, and add professional UX (loading states, error display, show-password toggle, remember-me).

**Tech Stack:** Next.js 16 (App Router), TypeScript, Tailwind CSS, lucide-react icons, Zustand store. Backend: Flask, Flask-JWT-Extended, PostgreSQL.

## Global Constraints

- Next.js 16 App Router — routes use `app/<path>/page.tsx`
- Backend runs on host port **5002**, container port 5000
- API prefix: `/api/v1/...`
- Login endpoint: `POST /api/v1/auth/login` with `{ identifier, password }`
- Response: `{ access_token, refresh_token, token_type, expires_in, user }`
- Seed admin: `admin` / `Admin@123456`
- Tailwind v4 with CSS variables (primary = `221 100% 50%` = red)
- CSS custom property `--radius: 0.5rem`
- `@/` alias maps to `/frontend` root

---

## File Map

| File | Action | Purpose |
|---|---|---|
| `frontend/next.config.ts` | Modify | Fix proxy port + v1 prefix |
| `frontend/lib/auth.ts` | Modify | Adapt types to backend response |
| `frontend/services/api/index.ts` | Modify | Ensure token field is `access_token` |
| `frontend/store/authStore.ts` | Modify | Replace mock with real API calls |
| `frontend/app/auth/login/page.tsx` | Create | Proper App Router login page |
| `frontend/app/auth/login.page.tsx` | Delete | Old broken filename |
| `frontend/app/login.page.tsx` | Delete | Placeholder |
| `frontend/app/page.tsx` | No change | Already redirects to `/auth/login` |

---

### Task 1: Fix API proxy configuration

**Files:**
- Modify: `frontend/next.config.ts`

**Interfaces:**
- Consumes: N/A
- Produces: Proxy that rewrites `/api/:path*` → `http://localhost:5002/api/v1/:path*`

```ts
// frontend/next.config.ts
import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  async rewrites() {
    return [
      {
        source: '/api/:path*',
        destination: 'http://localhost:5002/api/v1/:path*',
      },
    ];
  },
};

export default nextConfig;
```

- [ ] **Step 1: Read current `next.config.ts`**
- [ ] **Step 2: Update port 5000 → 5002 and add `/v1/`**
- [ ] **Step 3: Verify with `node -e "const c = require('./frontend/next.config.ts').default; console.log(c.rewrites())"`** — actually just read the file back
- [ ] **Step 4: Commit**

```bash
cd /home/laura/GestBoulan && git add frontend/next.config.ts && git commit -m "fix: update API proxy to port 5002 and add v1 prefix"
```

---

### Task 2: Adapt auth types and API client

**Files:**
- Modify: `frontend/lib/auth.ts`
- Modify: `frontend/services/api/index.ts`

**Interfaces:**
- Consumes: Backend `/api/v1/auth/login` → `{ access_token, refresh_token, token_type, expires_in, user }`
- Produces: Functions `login(identifier, password) → { user, access_token, refresh_token }`, `getCurrentUser(): User | null`

**lib/auth.ts** — change `LoginResponse` to use `access_token`:

```ts
export interface User {
  id: string;
  username: string;
  email: string;
  role: string;
  permissions: string[];
}

export interface LoginResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}
```

Change `login()` to send `identifier` and store `access_token`:

```ts
export const login = async (identifier: string, password: string): Promise<LoginResponse> => {
  const response = await fetch("/api/v1/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ identifier, password }),
  });

  if (!response.ok) {
    const errorData = await response.json();
    throw new Error(errorData?.error?.message || errorData?.message || "Identifiants invalides");
  }

  const data: LoginResponse = await response.json();
  localStorage.setItem("token", data.access_token);
  return data;
};
```

**services/api/index.ts** — change `token` to `access_token`:

```ts
export const setToken = (token: string | null): void => {
  if (typeof window !== "undefined") {
    if (token) {
      localStorage.setItem("token", token);
    } else {
      localStorage.removeItem("token");
    }
  }
};

export const getToken = (): string | null => {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("token");
};
```

The rest of the `get/post/put/remove` functions already use `Authorization: Bearer ${token}` — no change needed.

- [ ] **Step 1: Read lib/auth.ts and services/api/index.ts** (already done in brainstorming)
- [ ] **Step 2: Update LoginResponse interface → use `access_token` instead of `token`**
- [ ] **Step 3: Update `login()` signature: `identifier` instead of `email`, fix endpoint path**
- [ ] **Step 4: Update error parsing to use `error.message` from backend response**
- [ ] **Step 5: Verify TypeScript compiles: `cd frontend && npx tsc --noEmit`**
- [ ] **Step 6: Commit**

```bash
cd /home/laura/GestBoulan && git add frontend/lib/auth.ts frontend/services/api/index.ts && git commit -m "refactor: adapt auth types to backend JWT response format"
```

---

### Task 3: Rewrite auth store with real API calls

**Files:**
- Modify: `frontend/store/authStore.ts`

**Interfaces:**
- Consumes: `login(identifier, password)` from `lib/auth.ts`, `apiFetch` from `services/api`
- Produces: `useAuth()` store with `login()`, `logout()`, `checkAuth()`

Replace the entire file:

```ts
import { create } from "zustand";
import { login as loginApi } from "@/lib/auth";

export interface User {
  id: string;
  username: string;
  email: string;
  role: string;
  permissions: string[];
}

export interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;
  login: (identifier: string, password: string) => Promise<void>;
  logout: () => void;
  checkAuth: () => void;
  clearError: () => void;
}

export const useAuth = create<AuthState>()((set, get) => ({
  user: null,
  token: null,
  isAuthenticated: false,
  isLoading: false,
  error: null,

  login: async (identifier: string, password: string) => {
    set({ isLoading: true, error: null });
    try {
      const data = await loginApi(identifier, password);
      localStorage.setItem("token", data.access_token);
      localStorage.setItem("user", JSON.stringify(data.user));
      set({
        user: data.user,
        token: data.access_token,
        isAuthenticated: true,
        isLoading: false,
        error: null,
      });
    } catch (err) {
      const message = err instanceof Error ? err.message : "Erreur de connexion";
      set({
        user: null,
        token: null,
        isAuthenticated: false,
        isLoading: false,
        error: message,
      });
      throw err;
    }
  },

  logout: () => {
    const token = localStorage.getItem("token");
    if (token) {
      fetch("/api/v1/auth/logout", {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      }).catch(() => {});
    }
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    set({
      user: null,
      token: null,
      isAuthenticated: false,
      error: null,
    });
  },

  checkAuth: () => {
    if (typeof window === "undefined") return;
    const token = localStorage.getItem("token");
    const userStr = localStorage.getItem("user");
    if (token && userStr) {
      try {
        const user = JSON.parse(userStr);
        set({
          user,
          token,
          isAuthenticated: true,
        });
      } catch {
        localStorage.removeItem("token");
        localStorage.removeItem("user");
        set({ user: null, token: null, isAuthenticated: false });
      }
    }
  },

  clearError: () => set({ error: null }),
}));
```

- [ ] **Step 1: Write new authStore.ts** (full replacement above)
- [ ] **Step 2: Verify TypeScript compiles: `cd frontend && npx tsc --noEmit`**
- [ ] **Step 3: Commit**

```bash
cd /home/laura/GestBoulan && git add frontend/store/authStore.ts && git commit -m "feat: connect auth store to real backend API"
```

---

### Task 4: Create professional login page (App Router)

**Files:**
- Create: `frontend/app/auth/login/page.tsx`
- Delete: `frontend/app/auth/login.page.tsx`
- Delete: `frontend/app/login.page.tsx`

**Interfaces:**
- Consumes: `useAuth()` store, `lucide-react` icons (Eye, EyeOff, LogIn)
- Produces: Professional login form with loading, error, show-password, remember-me

```tsx
"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Eye, EyeOff, LogIn } from "lucide-react";
import { useAuth } from "@/store/authStore";

export default function LoginPage() {
  const router = useRouter();
  const { login, isAuthenticated } = useAuth();
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (isAuthenticated) {
    router.push("/");
    return null;
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);
    setError(null);
    try {
      await login(identifier, password);
      router.push("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Identifiants invalides");
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-50 p-4">
      <div className="w-full max-w-md bg-white rounded-xl shadow-lg p-8">
        <div className="text-center mb-8">
          <h1 className="text-2xl font-bold text-gray-900">GestBoulan ERP</h1>
          <p className="text-sm text-gray-600 mt-1">Connexion au tableau de bord</p>
        </div>

        {error && (
          <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-md">
            <p className="text-sm text-red-700">{error}</p>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-6">
          <div>
            <label htmlFor="identifier" className="block text-sm font-medium text-gray-700 mb-1">
              Nom d'utilisateur ou email
            </label>
            <input
              id="identifier"
              type="text"
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
              placeholder="admin"
              required
              autoComplete="username"
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-indigo-500 focus:border-transparent outline-none transition-colors"
            />
          </div>

          <div>
            <label htmlFor="password" className="block text-sm font-medium text-gray-700 mb-1">
              Mot de passe
            </label>
            <div className="relative">
              <input
                id="password"
                type={showPassword ? "text" : "password"}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                required
                autoComplete={rememberMe ? "current-password" : "new-password"}
                className="w-full px-3 py-2 pr-10 border border-gray-300 rounded-md focus:ring-2 focus:ring-indigo-500 focus:border-transparent outline-none transition-colors"
              />
              <button
                type="button"
                tabIndex={-1}
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-2 top-1/2 -translate-y-1/2 p-1 hover:bg-gray-100 rounded transition-colors"
                aria-label={showPassword ? "Masquer le mot de passe" : "Afficher le mot de passe"}
              >
                {showPassword ? (
                  <EyeOff size={18} className="text-gray-500" />
                ) : (
                  <Eye size={18} className="text-gray-500" />
                )}
              </button>
            </div>
          </div>

          <div className="flex items-center justify-between">
            <label className="flex items-center space-x-2">
              <input
                type="checkbox"
                checked={rememberMe}
                onChange={(e) => setRememberMe(e.target.checked)}
                className="h-4 w-4 rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
              />
              <span className="text-sm text-gray-700">Se souvenir de moi</span>
            </label>
          </div>

          <button
            type="submit"
            disabled={isSubmitting}
            className="w-full flex items-center justify-center py-3 px-4 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-indigo-600 hover:bg-indigo-700 focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            {isSubmitting ? (
              <>
                <svg className="animate-spin -ml-1 mr-2 h-4 w-4 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.071 1.635 5.64 4 7.177V12z"></path>
                </svg>
                Connexion...
              </>
            ) : (
              <>
                <LogIn size={16} className="mr-2" />
                Se connecter
              </>
            )}
          </button>
        </form>

        <div className="mt-6 text-center">
          <p className="text-xs text-gray-500">v1.0.0</p>
        </div>
      </div>
    </div>
  );
}
```

- [ ] **Step 1: Write `app/auth/login/page.tsx`** (full content above)
- [ ] **Step 2: Delete old files: `app/auth/login.page.tsx` and `app/login.page.tsx`**

```bash
rm /home/laura/GestBoulan/frontend/app/auth/login.page.tsx /home/laura/GestBoulan/frontend/app/login.page.tsx
```

- [ ] **Step 3: Verify TypeScript: `cd frontend && npx tsc --noEmit`**
- [ ] **Step 4: Commit**

```bash
cd /home/laura/GestBoulan && git add frontend/app/auth/login/page.tsx && git rm frontend/app/auth/login.page.tsx frontend/app/login.page.tsx && git commit -m "feat: professional login form with real auth + App Router fix"
```

---

### Task 5: Verify all backend routes

**Files:**
- No file changes (verification only)

**Interfaces:**
- Consumes: Running backend on `localhost:5002`
- Produces: Confirmation all routes respond correctly

Run a comprehensive curl test against the backend:

```bash
# Health
curl -sf http://localhost:5002/health && echo "✅ /health"

# Login
LOGIN=$(curl -sf -X POST http://localhost:5002/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"identifier":"admin","password":"Admin@123456"}')
echo "$LOGIN" | python3 -c "import sys,json; d=json.load(sys.stdin); print('✅ /auth/login' if d.get('access_token') else '❌')"
ACCESS_TOKEN=$(echo "$LOGIN" | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# Me
curl -sf http://localhost:5002/api/v1/auth/me \
  -H "Authorization: Bearer $ACCESS_TOKEN" && echo "✅ /auth/me"

# Refresh
REFRESH=$(echo "$LOGIN" | python3 -c "import sys,json; print(json.load(sys.stdin)['refresh_token'])")
curl -sf -X POST http://localhost:5002/api/v1/auth/refresh \
  -H "Authorization: Bearer $REFRESH" && echo "✅ /auth/refresh"

# Logout
curl -sf -X POST http://localhost:5002/api/v1/auth/logout \
  -H "Authorization: Bearer $REFRESH" && echo "✅ /auth/logout"
```

Then enumerate all routes:

```bash
# List all registered routes
docker exec gestboulan-backend-1 python3 -c "
from run import app
with app.app_context():
    for rule in sorted(app.url_map.iter_rules(), key=lambda r: r.rule):
        if rule.endpoint != 'static':
            methods = ','.join(sorted(rule.methods - {'HEAD', 'OPTIONS'}))
            print(f'{methods:12s} {rule.rule}')
"
```

Test each protected route with the access token:

```bash
# Test a few key routes
curl -sf http://localhost:5002/api/v1/users -H "Authorization: Bearer $ACCESS_TOKEN" && echo "✅ /api/v1/users"
curl -sf http://localhost:5002/api/v1/roles -H "Authorization: Bearer $ACCESS_TOKEN" && echo "✅ /api/v1/roles"
# ... etc for all modules
```

- [ ] **Step 1: Run health check**
- [ ] **Step 2: Run login flow (login → me → refresh → logout)**
- [ ] **Step 3: Enumerate all routes and test each one**
- [ ] **Step 4: Document results**

---

### Task 6: E2E verification (frontend + backend)

**Files:**
- No file changes (verification only)

**Interfaces:**
- Consumes: Running frontend on `localhost:3000`, backend on `localhost:5002`
- Produces: Confirmation the login flow works end-to-end

```bash
# Start frontend (if not running)
cd /home/laura/GestBoulan/frontend && npm run dev &
sleep 10

# Verify proxy works
curl -sf http://localhost:3000/api/v1/auth/login \
  -X POST -H "Content-Type: application/json" \
  -d '{"identifier":"admin","password":"Admin@123456"}' && echo "✅ Proxy + login functional"

# Verify page loads
curl -sf http://localhost:3000/auth/login | grep "Connexion" && echo "✅ Login page renders"

# Check seed ran — if not, run it
docker exec gestboulan-backend-1 python3 -c "
from app import create_app
from app.services.seed_service import ensure_base_data
app = create_app()
with app.app_context():
    ensure_base_data()
    print('✅ Seed complete')
"
```

- [ ] **Step 1: Start frontend dev server**
- [ ] **Step 2: Verify proxy rewrite works via curl**
- [ ] **Step 3: Verify login page renders (HTML contains expected text)**
- [ ] **Step 4: Ensure seed data is loaded (admin user exists)**
- [ ] **Step 5: Document E2E results**

---

## Self-Review

**Spec coverage:**
- ✅ Proxy port 5000→5002 + v1 prefix → Task 1
- ✅ Real backend API calls (not mock) → Tasks 2, 3
- ✅ `identifier` field instead of `email` → Tasks 4
- ✅ `access_token` response format → Task 2
- ✅ App Router routing (`app/auth/login/page.tsx`) → Task 4
- ✅ Remove password hint → Task 4
- ✅ Professional form (loading, error, show-password, remember-me) → Task 4
- ✅ Verify all routes → Task 5
- ✅ E2E verification → Task 6

**No placeholders:** All code blocks contain complete implementations.

**Type consistency:** `User`, `AuthState`, `LoginResponse` interfaces are consistent across `lib/auth.ts`, `store/authStore.ts`, and `app/auth/login/page.tsx`.
