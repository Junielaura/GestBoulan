# Dashboards Ventes / Comptabilité / Production Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Créer 3 pages dashboard par module (`/dashboard/ventes`, `/dashboard/comptabilite`, `/dashboard/production`), brancher le sous-menu sidebar + middleware, et alléger `/dashboard` en synthèse globale.

**Architecture:** Aucun endpoint backend ajouté. Réutilisation stricte des patterns existants : `AppShell`, `PageHeader`, `KpiCard`, `useApiList` + `apiFetchRaw` (pattern `.items`), `useRouteGuard({permission})` pour la protection, table HTML simple (même classes Tailwind que les alertes existantes) pour les listes récentes.

**Tech Stack:** Next.js 16 App Router, TypeScript strict (zéro `any`), Tailwind CSS 4, Vitest + React Testing Library.

## Global Constraints

- TypeScript strict — pas de `any` (utiliser des types explicites ou `unknown` + narrowing).
- Chaque `page.tsx` commence par `"use client";`.
- Backend `permissions.py` est la SOURCE DE VÉRITÉ — aucune nouvelle permission créée (on réutilise `dashboard.read`, `sales.read`, `accounting.read`, `production.read`, déjà synchronisées dans `rbac.ts`).
- Labels UI en français. Slugs de route en français : `/dashboard/ventes`, `/dashboard/comptabilite`, `/dashboard/production`.
- Aucune nouvelle dépendance npm.
- Un commit par tâche, message en français impératif court (ex: `feat(dashboard): ...`).

---

## File Structure

| Fichier | Responsabilité |
|---------|----------------|
| `frontend/lib/route-permissions.ts` (create) | Table ROUTE_PERMISSIONS + `permissionForPath()` purs (extraits de `middleware.ts`, sans import `next/*` → testable en Vitest) |
| `frontend/middleware.ts` (modify) | Importe depuis `@/lib/route-permissions`, ajoute 3 entrées spécifiques |
| `frontend/components/layout/Sidebar.tsx` (modify) | "Tableau de bord" devient menu parent avec sous-menu Vue globale / Ventes / Comptabilité / Production |
| `frontend/app/dashboard/ventes/page.tsx` (create) | KPI ventes + 5 dernières commandes + alerte |
| `frontend/app/dashboard/comptabilite/page.tsx` (create) | KPI compta + factures en retard + alertes |
| `frontend/app/dashboard/production/page.tsx` (create) | KPI production + OF en cours + alerte |
| `frontend/app/dashboard/page.tsx` (modify) | Synthèse : 4 chiffres clés + 3 cartes-liens + alertes + raccourcis |
| `frontend/tests/lib/route-permissions.test.ts` (create) | Tests unitaires du mapping route → permission |
| `frontend/tests/components/DashboardSidebar.test.tsx` (create) | Test filtrage/affichage du sous-menu |
| `frontend/tests/components/DashboardSubpages.test.tsx` (create) | Tests des 3 pages + garde d'accès |

---

### Task 1: Extraire les permissions de routes + couvrir `/dashboard/*`

**Files:**
- Create: `frontend/lib/route-permissions.ts`
- Modify: `frontend/middleware.ts:29-48` (remplacer la table locale par l'import), `frontend/middleware.ts:82-93` (remplacer `permissionForPath` locale par l'import)
- Test: `frontend/tests/lib/route-permissions.test.ts`

**Interfaces:**
- Produces: `export const ROUTE_PERMISSIONS: ReadonlyArray<{ prefix: string; permission: string }>` et `export function permissionForPath(pathname: string): string | null` depuis `@/lib/route-permissions`. Règle : match si `pathname === prefix || pathname.startsWith(prefix + "/")`, le préfixe le plus long gagne.

- [ ] **Step 1: Write the failing test**

```ts
import { describe, expect, it } from "vitest";
import { permissionForPath } from "@/lib/route-permissions";

describe("permissionForPath", () => {
  it("retourne dashboard.read pour /dashboard", () => {
    expect(permissionForPath("/dashboard")).toBe("dashboard.read");
  });
  it("route les sous-dashboards vers leur permission module", () => {
    expect(permissionForPath("/dashboard/ventes")).toBe("sales.read");
    expect(permissionForPath("/dashboard/comptabilite")).toBe("accounting.read");
    expect(permissionForPath("/dashboard/production")).toBe("production.read");
  });
  it("le préfixe le plus long gagne", () => {
    expect(permissionForPath("/sales/orders")).toBe("sales.read");
  });
  it("retourne null pour une route inconnue", () => {
    expect(permissionForPath("/inexistante")).toBeNull();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `npx vitest run tests/lib/route-permissions.test.ts` (workdir: `frontend/`)
Expected: FAIL with "Failed to resolve import @/lib/route-permissions"

- [ ] **Step 3: Create `frontend/lib/route-permissions.ts`**

```ts
// Table route -> permission requise (source : Sidebar.tsx + useRouteGuard).
// Le préfixe le plus long gagne, donc les sous-dashboards prennent le pas sur /dashboard.
export const ROUTE_PERMISSIONS: ReadonlyArray<{ prefix: string; permission: string }> = [
  { prefix: "/dashboard/ventes", permission: "sales.read" },
  { prefix: "/dashboard/comptabilite", permission: "accounting.read" },
  { prefix: "/dashboard/production", permission: "production.read" },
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
  { prefix: "/deliveries", permission: "delivery.read" },
  { prefix: "/billing", permission: "invoice.read" },
  { prefix: "/accounting", permission: "accounting.read" },
  { prefix: "/settings", permission: "settings.update" },
  { prefix: "/account", permission: "dashboard.read" },
];

export function permissionForPath(pathname: string): string | null {
  let best: { prefix: string; permission: string } | null = null;
  for (const entry of ROUTE_PERMISSIONS) {
    if (pathname === entry.prefix || pathname.startsWith(`${entry.prefix}/`)) {
      if (!best || entry.prefix.length > best.prefix.length) best = entry;
    }
  }
  return best ? best.permission : null;
}
```

- [ ] **Step 4: Update `frontend/middleware.ts` to import from the lib**

Replace lines 28-48 (`ROUTE_PERMISSIONS` table) with:

```ts
import { ROUTE_PERMISSIONS } from "@/lib/route-permissions";
```

Replace lines 82-93 (`permissionForPath` function) with:

```ts
import { permissionForPath } from "@/lib/route-permissions";
```

Merge both into a single import line at the top (next to the existing `next/server` import):

```ts
import { ROUTE_PERMISSIONS, permissionForPath } from "@/lib/route-permissions";
```

Keep all other middleware code byte-identical (the `for (const entry of ROUTE_PERMISSIONS)` loop in `permissionForPath` disappears with the function; `middleware()` keeps calling `permissionForPath(pathname)` unchanged). `ROUTE_PERMISSIONS` is still referenced nowhere else in middleware.ts after the move — if unused, do NOT import it (import only `permissionForPath`).

- [ ] **Step 5: Run test to verify it passes**

Run: `npx vitest run tests/lib/route-permissions.test.ts` (workdir: `frontend/`)
Expected: 4 passed

- [ ] **Step 6: Typecheck**

Run: `npx tsc --noEmit` (workdir: `frontend/`)
Expected: no output (clean)

- [ ] **Step 7: Commit**

```bash
git add frontend/lib/route-permissions.ts frontend/middleware.ts frontend/tests/lib/route-permissions.test.ts
git commit -m "feat(dashboard): permissions middleware pour /dashboard/ventes, /dashboard/comptabilite, /dashboard/production"
```

---

### Task 2: Sous-menu "Tableau de bord" dans la Sidebar

**Files:**
- Modify: `frontend/components/layout/Sidebar.tsx:43-44`
- Test: `frontend/tests/components/DashboardSidebar.test.tsx`

**Interfaces:**
- Consumes: `SubItemDef`, `NavItemDef` (déjà définis dans Sidebar.tsx), filtrage existant `permissions.includes()` — aucun changement de logique, uniquement la donnée NAV_ITEMS.
- Produces: entrée "Tableau de bord" avec `submenu` de 4 items.

- [ ] **Step 1: Write the failing test**

```tsx
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { Sidebar } from "@/components/layout/Sidebar";
import { useAuth, type User } from "@/store/authStore";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  usePathname: () => "/dashboard",
}));

function mockAuth(permissions: string[]) {
  useAuth.setState({
    user: {
      id: 1, username: "tester", email: "test@test.com", full_name: "Test User",
      is_active: true, roles: ["COMMERCIAL"], permissions,
      last_login_at: null, created_at: null,
    } satisfies User,
    isAuthenticated: true, isLoading: false, error: null,
  });
}

describe("DashboardSidebar", () => {
  it("affiche le sous-menu Ventes pour un commercial", () => {
    mockAuth(["dashboard.read", "sales.read"]);
    render(<Sidebar />);
    fireEvent.click(screen.getByText("Tableau de bord"));
    expect(screen.getByText("Ventes").closest("a")).toHaveAttribute("href", "/dashboard/ventes");
  });
  it("masque Comptabilité sans la permission", () => {
    mockAuth(["dashboard.read", "sales.read"]);
    render(<Sidebar />);
    fireEvent.click(screen.getByText("Tableau de bord"));
    expect(screen.queryByText("Comptabilité")).toBeNull();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `npx vitest run tests/components/DashboardSidebar.test.tsx` (workdir: `frontend/`)
Expected: FAIL — "Ventes" link not found (submenu does not exist yet)

- [ ] **Step 3: Add the submenu in `Sidebar.tsx`**

Replace line 44:

```ts
{ label: "Tableau de bord", href: "/dashboard", icon: LayoutDashboard, permission: "dashboard.read" },
```

with:

```ts
{
  label: "Tableau de bord",
  href: "/dashboard",
  icon: LayoutDashboard,
  permission: "dashboard.read",
  submenu: [
    { label: "Vue globale", href: "/dashboard", permission: "dashboard.read" },
    { label: "Ventes", href: "/dashboard/ventes", permission: "sales.read" },
    { label: "Comptabilité", href: "/dashboard/comptabilite", permission: "accounting.read" },
    { label: "Production", href: "/dashboard/production", permission: "production.read" },
  ],
},
```

No other Sidebar.tsx change (le rendu `hasSub`/filtrage existe déjà lignes 110-161).

- [ ] **Step 4: Run test to verify it passes**

Run: `npx vitest run tests/components/DashboardSidebar.test.tsx` (workdir: `frontend/`)
Expected: 2 passed

- [ ] **Step 5: Commit**

```bash
git add frontend/components/layout/Sidebar.tsx frontend/tests/components/DashboardSidebar.test.tsx
git commit -m "feat(dashboard): sous-menu Tableau de bord (globale, ventes, comptabilite, production)"
```

---

### Task 3: Page `/dashboard/ventes`

**Files:**
- Create: `frontend/app/dashboard/ventes/page.tsx`
- Test: covered in Task 6 file? No — test here in `frontend/tests/components/DashboardSubpages.test.tsx` (describe block "VentesPage"). The test file is created in this task and extended by Tasks 4-5.

**Interfaces:**
- Consumes: `salesApi.getOrders({page, limit})` → `{ items: SalesOrder[]; total: number }` ; `SalesOrder { id, reference, customer_id, customer_name?, status, total_amount? }`.
- Produces: default export `VentesDashboardPage`. Guard: `useRouteGuard({ permission: "sales.read" })`.

- [ ] **Step 1: Write the failing test** (create `frontend/tests/components/DashboardSubpages.test.tsx`)

```tsx
import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { useAuth, type User } from "@/store/authStore";
import VentesPage from "@/app/dashboard/ventes/page";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  usePathname: () => "/dashboard/ventes",
}));

function mockResponse(body: unknown) {
  return { ok: true, status: 200, json: async () => body, text: async () => JSON.stringify(body), headers: new Map() } as unknown as Response;
}

function mockAuth(permissions: string[], isAuthenticated = true) {
  useAuth.setState({
    user: isAuthenticated ? {
      id: 1, username: "tester", email: "test@test.com", full_name: "Test User",
      is_active: true, roles: ["COMMERCIAL"], permissions,
      last_login_at: null, created_at: null,
    } satisfies User : null,
    isAuthenticated, isLoading: false, error: null,
  });
}

const ORDERS = {
  items: [
    { id: 1, reference: "CMD-001", customer_id: 1, customer_name: "Client A", status: "delivered", total_amount: 15000 },
    { id: 2, reference: "CMD-002", customer_id: 2, customer_name: "Client B", status: "draft", total_amount: 8000 },
  ],
  total: 2, page: 1, limit: 100,
};

describe("VentesPage", () => {
  it("affiche les KPI ventes et les dernières commandes", async () => {
    mockAuth(["dashboard.read", "sales.read"]);
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(mockResponse(ORDERS)));
    render(<VentesPage />);
    await waitFor(() => expect(screen.getByText("Chiffre d'affaires")).toBeDefined());
    expect(screen.getByText("CMD-001")).toBeDefined();
    expect(screen.getByText("Client A")).toBeDefined();
  });
  it("rend null sans la permission sales.read", () => {
    mockAuth(["dashboard.read"]);
    const { container } = render(<VentesPage />);
    expect(container.firstChild).toBeNull();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `npx vitest run tests/components/DashboardSubpages.test.tsx` (workdir: `frontend/`)
Expected: FAIL with "Failed to resolve import @/app/dashboard/ventes/page"

- [ ] **Step 3: Create `frontend/app/dashboard/ventes/page.tsx`**

```tsx
"use client";

import { useCallback } from "react";
import Link from "next/link";
import { BadgePercent, Clock, ShoppingCart, Wallet } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { KpiCard } from "@/components/shared/KpiCard";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { useApiList } from "@/hooks/use-api-list";
import { salesApi, type SalesOrder } from "@/services/api/salesApi";
import { formatCurrency } from "@/lib/format";

export default function VentesDashboardPage() {
  const { allowed } = useRouteGuard({ permission: "sales.read" });

  const fetchOrders = useCallback(
    async () => (await salesApi.getOrders({ page: 1, limit: 100 })).items as SalesOrder[],
    []
  );
  const { data: orders, loading: ordersLoading, error: ordersError } =
    useApiList<SalesOrder>(fetchOrders);

  if (!allowed) return null;

  const totalRevenue = orders.reduce((sum, o) => sum + (o.total_amount || 0), 0);
  const shippedOrders = orders.filter((o) => o.status === "delivered" || o.status === "shipped").length;
  const pendingOrders = orders.filter((o) => o.status === "draft" || o.status === "validated").length;
  const avgTicket = orders.length > 0 ? totalRevenue / orders.length : 0;
  const recentOrders = orders.slice(0, 5);

  return (
    <AppShell>
      <PageHeader
        title="Dashboard Ventes"
        description="Chiffre d'affaires, commandes et pipeline commercial"
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard title="Chiffre d'affaires" value={formatCurrency(totalRevenue)} subtitle={`${orders.length} commandes`} icon={<BadgePercent className="h-5 w-5" />} loading={ordersLoading} error={ordersError !== null} />
        <KpiCard title="Commandes livrées" value={shippedOrders} subtitle={`sur ${orders.length} commandes`} icon={<ShoppingCart className="h-5 w-5" />} loading={ordersLoading} error={ordersError !== null} />
        <KpiCard title="En attente" value={pendingOrders} subtitle="brouillon / validée" icon={<Clock className="h-5 w-5" />} loading={ordersLoading} error={ordersError !== null} />
        <KpiCard title="Ticket moyen" value={formatCurrency(avgTicket)} subtitle="par commande" icon={<Wallet className="h-5 w-5" />} loading={ordersLoading} error={ordersError !== null} />
      </div>

      <div className="mt-6">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-sm font-medium text-muted-foreground">Dernières commandes</h2>
          <Link href="/sales/orders" className="text-xs font-medium text-brand hover:underline">
            Voir tout
          </Link>
        </div>
        <div className="overflow-hidden rounded-lg border border-border bg-card">
          {recentOrders.length === 0 ? (
            <p className="p-4 text-sm text-muted-foreground">Aucune commande pour le moment.</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border text-left text-xs text-muted-foreground">
                  <th className="p-3 font-medium">Référence</th>
                  <th className="p-3 font-medium">Client</th>
                  <th className="p-3 font-medium">Montant</th>
                  <th className="p-3 font-medium">Statut</th>
                </tr>
              </thead>
              <tbody>
                {recentOrders.map((o) => (
                  <tr key={o.id} className="border-b border-border last:border-0">
                    <td className="p-3 font-medium">{o.reference}</td>
                    <td className="p-3 text-muted-foreground">{o.customer_name || `Client #${o.customer_id}`}</td>
                    <td className="p-3">{formatCurrency(o.total_amount || 0)}</td>
                    <td className="p-3 text-muted-foreground">{o.status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {pendingOrders > 0 && (
        <div className="mt-6">
          <h2 className="mb-3 text-sm font-medium text-muted-foreground">Alertes</h2>
          <div className="rounded-lg border border-yellow-500 bg-yellow-50/20 p-3">
            <p className="text-sm font-medium">Commandes en attente</p>
            <p className="text-xs text-muted-foreground">{pendingOrders} commandes sont en état brouillon/validée</p>
          </div>
        </div>
      )}
    </AppShell>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `npx vitest run tests/components/DashboardSubpages.test.tsx` (workdir: `frontend/`)
Expected: 2 passed

- [ ] **Step 5: Commit**

```bash
git add frontend/app/dashboard/ventes/page.tsx frontend/tests/components/DashboardSubpages.test.tsx
git commit -m "feat(dashboard): page dashboard ventes (KPI + dernieres commandes)"
```

---

### Task 4: Page `/dashboard/comptabilite`

**Files:**
- Create: `frontend/app/dashboard/comptabilite/page.tsx`
- Test: extend `frontend/tests/components/DashboardSubpages.test.tsx` (describe "ComptaPage")

**Interfaces:**
- Consumes: `billingApi.getInvoices({page, limit})` → `{ items: Invoice[]; total: number }` ; `Invoice { id, reference, status, due_date: string | null, tax_amount, total_amount }` ; `billingApi.getLettrageStats({page: 1, limit: 1})` → `{ items: Array<{ total_lettrage: number; payed_invoices: number; pending_lettrage: number; total_unpaid: number }> }` (même usage que `dashboard/page.tsx:65-72`).
- Produces: default export `ComptabiliteDashboardPage`. Guard: `useRouteGuard({ permission: "accounting.read" })`.

- [ ] **Step 1: Write the failing test** (append to `DashboardSubpages.test.tsx`)

```tsx
import ComptaPage from "@/app/dashboard/comptabilite/page";

const INVOICES = {
  items: [
    { id: 1, reference: "FAC-001", invoice_type: "sale", status: "unpaid", issue_date: "2026-09-01", due_date: "2020-01-01", payment_date: null, subtotal: 10000, tax_amount: 1925, total_amount: 11925, discount_amount: 0, notes: null, customer_id: 1, supplier_id: null, cancelled_at: null },
  ],
  total: 1, page: 1, limit: 100,
};

describe("ComptaPage", () => {
  it("affiche les KPI compta et les factures en retard", async () => {
    mockAuth(["dashboard.read", "accounting.read"]);
    vi.stubGlobal("fetch", vi.fn().mockImplementation((url: string | Request) => {
      const u = url instanceof Request ? url.url : String(url);
      if (u.includes("lettrage")) return Promise.resolve(mockResponse({ items: [], total: 0 }));
      return Promise.resolve(mockResponse(INVOICES));
    }));
    render(<ComptaPage />);
    await waitFor(() => expect(screen.getByText("TVA collectée")).toBeDefined());
    expect(screen.getByText("FAC-001")).toBeDefined();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `npx vitest run tests/components/DashboardSubpages.test.tsx` (workdir: `frontend/`)
Expected: FAIL with "Failed to resolve import @/app/dashboard/comptabilite/page"

- [ ] **Step 3: Create `frontend/app/dashboard/comptabilite/page.tsx`**

```tsx
"use client";

import { useCallback } from "react";
import Link from "next/link";
import { BadgePercent, FileWarning, Folder, Wallet } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { KpiCard } from "@/components/shared/KpiCard";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { useApiList } from "@/hooks/use-api-list";
import { accountingApi, type JournalEntry } from "@/services/api/accountingApi";
import { billingApi, type Invoice } from "@/services/api/billingApi";
import { formatCurrency } from "@/lib/format";

interface LettrageStats {
  total_lettrage: number;
  payed_invoices: number;
  pending_lettrage: number;
  total_unpaid: number;
}

export default function ComptabiliteDashboardPage() {
  const { allowed } = useRouteGuard({ permission: "accounting.read" });

  const fetchInvoices = useCallback(
    async () => (await billingApi.getInvoices({ page: 1, limit: 100 })).items as Invoice[],
    []
  );
  const fetchJournalEntries = useCallback(
    async () => (await accountingApi.getJournalEntries({ page: 1, limit: 50 })).items as JournalEntry[],
    []
  );
  const fetchLettrageStats = useCallback(async () => {
    const res = await billingApi.getLettrageStats({ page: 1, limit: 1 });
    const stats = (res as unknown as { items?: LettrageStats[] }).items?.[0];
    return [stats ?? { total_lettrage: 0, payed_invoices: 0, pending_lettrage: 0, total_unpaid: 0 }];
  }, []);

  const { data: invoices, loading: invoicesLoading, error: invoicesError } =
    useApiList<Invoice>(fetchInvoices);
  const { data: journalEntries, loading: journalLoading, error: journalError } =
    useApiList<JournalEntry>(fetchJournalEntries);
  const { data: lettrage, loading: lettrageLoading, error: lettrageError } =
    useApiList<LettrageStats>(fetchLettrageStats);

  if (!allowed) return null;

  const totalTva = invoices.reduce((sum, inv) => sum + (inv.tax_amount || 0), 0);
  const overdueInvoices = invoices.filter(
    (inv) => inv.due_date && new Date(inv.due_date) < new Date() && inv.status !== "paid"
  );
  const stats = lettrage[0] ?? { total_lettrage: 0, payed_invoices: 0, pending_lettrage: 0, total_unpaid: 0 };

  return (
    <AppShell>
      <PageHeader
        title="Dashboard Comptabilité"
        description="TVA, impayés, écrits comptables et lettrage"
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard title="TVA collectée" value={formatCurrency(totalTva)} subtitle={`sur ${invoices.length} factures`} icon={<BadgePercent className="h-5 w-5" />} loading={invoicesLoading} error={invoicesError !== null} />
        <KpiCard title="Factures en retard" value={overdueInvoices.length} subtitle="impayées" icon={<FileWarning className="h-5 w-5" />} loading={invoicesLoading} error={invoicesError !== null} />
        <KpiCard title="Écrits comptables" value={journalEntries.length} subtitle="journal" icon={<Folder className="h-5 w-5" />} loading={journalLoading} error={journalError !== null} />
        <KpiCard title="Lettrage total" value={formatCurrency(stats.total_lettrage)} subtitle={`${stats.payed_invoices} payés / ${stats.pending_lettrage} en attente`} icon={<Wallet className="h-5 w-5" />} loading={lettrageLoading} error={lettrageError !== null} />
      </div>

      <div className="mt-6">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-sm font-medium text-muted-foreground">Factures en retard</h2>
          <Link href="/billing" className="text-xs font-medium text-brand hover:underline">
            Voir tout
          </Link>
        </div>
        <div className="overflow-hidden rounded-lg border border-border bg-card">
          {overdueInvoices.length === 0 ? (
            <p className="p-4 text-sm text-muted-foreground">Aucune facture en retard.</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border text-left text-xs text-muted-foreground">
                  <th className="p-3 font-medium">Référence</th>
                  <th className="p-3 font-medium">Échéance</th>
                  <th className="p-3 font-medium">Montant</th>
                </tr>
              </thead>
              <tbody>
                {overdueInvoices.slice(0, 5).map((inv) => (
                  <tr key={inv.id} className="border-b border-border last:border-0">
                    <td className="p-3 font-medium">{inv.reference}</td>
                    <td className="p-3 text-muted-foreground">
                      {inv.due_date ? new Date(inv.due_date).toLocaleDateString("fr-FR") : "—"}
                    </td>
                    <td className="p-3">{formatCurrency(inv.total_amount || 0)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {stats.pending_lettrage > 0 && (
        <div className="mt-6">
          <h2 className="mb-3 text-sm font-medium text-muted-foreground">Alertes</h2>
          <div className="rounded-lg border border-yellow-500 bg-yellow-50/20 p-3">
            <p className="text-sm font-medium">Lettrage en attente</p>
            <p className="text-xs text-muted-foreground">{stats.pending_lettrage} paiements en attente de lettrage</p>
          </div>
        </div>
      )}
    </AppShell>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `npx vitest run tests/components/DashboardSubpages.test.tsx` (workdir: `frontend/`)
Expected: all tests passed (ventes 2 + compta 1)

- [ ] **Step 5: Commit**

```bash
git add frontend/app/dashboard/comptabilite/page.tsx frontend/tests/components/DashboardSubpages.test.tsx
git commit -m "feat(dashboard): page dashboard comptabilite (KPI + factures en retard)"
```

---

### Task 5: Page `/dashboard/production`

**Files:**
- Create: `frontend/app/dashboard/production/page.tsx`
- Test: extend `frontend/tests/components/DashboardSubpages.test.tsx` (describe "ProductionPage")

**Interfaces:**
- Consumes: `productionApi.getOrders({page, limit})` → `{ items: ProductionOrder[]; total: number }` ; `ProductionOrder { id, reference, product_label?, qty_prevue, status, date_planifiee }`. Statuts reels : `"en_production"`, `"planifie"`, `"valide"`, `"libere"` (cf. `dashboard/page.tsx:149-153`).
- Produces: default export `ProductionDashboardPage`. Guard: `useRouteGuard({ permission: "production.read" })`.

- [ ] **Step 1: Write the failing test** (append to `DashboardSubpages.test.tsx`)

```tsx
import ProductionPage from "@/app/dashboard/production/page";

const PROD_ORDERS = {
  items: [
    { id: 1, reference: "OF-001", product_id: 1, product_label: "Pain classique", recipe_version_id: 1, work_center_id: null, qty_prevue: 500, qty_produite: 100, qty_rejetee: 0, pertes_qty: 0, rendement: null, status: "en_production", priority: "normale", is_urgent: false, date_planifiee: null },
    { id: 2, reference: "OF-002", product_id: 2, product_label: "Baguette", recipe_version_id: 1, work_center_id: null, qty_prevue: 300, qty_produite: 0, qty_rejetee: 0, pertes_qty: 0, rendement: null, status: "planifie", priority: "normale", is_urgent: false, date_planifiee: null },
  ],
  total: 2, page: 1, limit: 100,
};

describe("ProductionPage", () => {
  it("affiche les KPI production et les OF en cours", async () => {
    mockAuth(["dashboard.read", "production.read"]);
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(mockResponse(PROD_ORDERS)));
    render(<ProductionPage />);
    await waitFor(() => expect(screen.getByText("Ordres fabrication")).toBeDefined());
    expect(screen.getByText("OF-001")).toBeDefined();
    expect(screen.getByText("Pain classique")).toBeDefined();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `npx vitest run tests/components/DashboardSubpages.test.tsx` (workdir: `frontend/`)
Expected: FAIL with "Failed to resolve import @/app/dashboard/production/page"

- [ ] **Step 3: Create `frontend/app/dashboard/production/page.tsx`**

```tsx
"use client";

import { useCallback } from "react";
import Link from "next/link";
import { Calendar, Clock, Package } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { KpiCard } from "@/components/shared/KpiCard";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { useApiList } from "@/hooks/use-api-list";
import { productionApi, type ProductionOrder } from "@/services/api/productionApi";
import { formatCurrency } from "@/lib/format";

export default function ProductionDashboardPage() {
  const { allowed } = useRouteGuard({ permission: "production.read" });

  const fetchProductionOrders = useCallback(
    async () => (await productionApi.getOrders({ page: 1, limit: 100 })).items as ProductionOrder[],
    []
  );
  const { data: productionOrders, loading, error } =
    useApiList<ProductionOrder>(fetchProductionOrders);

  if (!allowed) return null;

  const total = productionOrders.length;
  const inProduction = productionOrders.filter((o) => o.status === "en_production").length;
  const planned = productionOrders.filter((o) => o.status === "planifie" || o.status === "valide").length;
  const annualBudget = productionOrders.reduce((sum, o) => sum + (o.qty_prevue || 0), 0);
  const ongoing = productionOrders
    .filter((o) => o.status === "en_production" || o.status === "planifie" || o.status === "valide")
    .slice(0, 5);

  return (
    <AppShell>
      <PageHeader
        title="Dashboard Production"
        description="Ordres de fabrication, avancement et quantités prévues"
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard title="Ordres fabrication" value={total} subtitle="total" icon={<Calendar className="h-5 w-5" />} loading={loading} error={error !== null} />
        <KpiCard title="En production" value={inProduction} subtitle={`sur ${total}`} icon={<Clock className="h-5 w-5" />} loading={loading} error={error !== null} />
        <KpiCard title="Planifié" value={planned} subtitle={`sur ${total}`} icon={<Package className="h-5 w-5" />} loading={loading} error={error !== null} />
        <KpiCard title="Budget annuel" value={formatCurrency(annualBudget)} subtitle="qté prévue" icon={<Package className="h-5 w-5" />} loading={loading} error={error !== null} />
      </div>

      <div className="mt-6">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-sm font-medium text-muted-foreground">OF en cours</h2>
          <Link href="/production" className="text-xs font-medium text-brand hover:underline">
            Voir tout
          </Link>
        </div>
        <div className="overflow-hidden rounded-lg border border-border bg-card">
          {ongoing.length === 0 ? (
            <p className="p-4 text-sm text-muted-foreground">Aucun ordre de fabrication en cours.</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border text-left text-xs text-muted-foreground">
                  <th className="p-3 font-medium">Référence</th>
                  <th className="p-3 font-medium">Produit</th>
                  <th className="p-3 font-medium">Qté prévue</th>
                  <th className="p-3 font-medium">Statut</th>
                </tr>
              </thead>
              <tbody>
                {ongoing.map((o) => (
                  <tr key={o.id} className="border-b border-border last:border-0">
                    <td className="p-3 font-medium">{o.reference}</td>
                    <td className="p-3 text-muted-foreground">{o.product_label || `Produit #${o.product_id}`}</td>
                    <td className="p-3">{o.qty_prevue}</td>
                    <td className="p-3 text-muted-foreground">{o.status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {inProduction > 0 && (
        <div className="mt-6">
          <h2 className="mb-3 text-sm font-medium text-muted-foreground">Alertes</h2>
          <div className="rounded-lg border border-blue-500 bg-blue-50/20 p-3">
            <p className="text-sm font-medium">En production</p>
            <p className="text-xs text-muted-foreground">{inProduction} ordres de fabrication en cours</p>
          </div>
        </div>
      )}
    </AppShell>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `npx vitest run tests/components/DashboardSubpages.test.tsx` (workdir: `frontend/`)
Expected: all tests passed (ventes 2 + compta 1 + production 1)

- [ ] **Step 5: Commit**

```bash
git add frontend/app/dashboard/production/page.tsx frontend/tests/components/DashboardSubpages.test.tsx
git commit -m "feat(dashboard): page dashboard production (KPI + OF en cours)"
```

---

### Task 6: Alléger `/dashboard` en synthèse globale

**Files:**
- Modify: `frontend/app/dashboard/page.tsx` (réécriture ciblée : garder 4 chiffres clés + 3 cartes-liens + alertes + raccourcis ; supprimer les 13 KpiCard détaillées et les fetches devenus inutiles `customers`, `products`, `materials`, `controls`, `journalEntries`, `planning`)
- Test: create `frontend/tests/components/DashboardPage.test.tsx`

**Interfaces:**
- Consumes: `salesApi.getOrders`, `billingApi.getInvoices`, `productionApi.getOrders`, `billingApi.getLettrageStats` (mêmes signatures que Tasks 3-5).
- Produces: inchangé (default export `DashboardPage`, guard sans permission).

- [ ] **Step 1: Write the failing test**

```tsx
import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { useAuth, type User } from "@/store/authStore";
import DashboardPage from "@/app/dashboard/page";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  usePathname: () => "/dashboard",
}));

function mockResponse(body: unknown) {
  return { ok: true, status: 200, json: async () => body, text: async () => JSON.stringify(body), headers: new Map() } as unknown as Response;
}

describe("DashboardPage", () => {
  it("affiche la synthèse et les liens vers les 3 dashboards", async () => {
    useAuth.setState({
      user: {
        id: 1, username: "admin", email: "admin@gestboulan.local", full_name: "Admin",
        is_active: true, roles: ["ADMINISTRATEUR"],
        permissions: ["dashboard.read", "sales.read", "production.read"],
        last_login_at: null, created_at: null,
      } satisfies User,
      isAuthenticated: true, isLoading: false, error: null,
    });
    vi.stubGlobal("fetch", vi.fn().mockImplementation((url: string | Request) => {
      const u = url instanceof Request ? url.url : String(url);
      if (u.includes("lettrage")) return Promise.resolve(mockResponse({ items: [], total: 0 }));
      return Promise.resolve(mockResponse({ items: [], total: 0, page: 1, limit: 100 }));
    }));
    render(<DashboardPage />);
    await waitFor(() => expect(screen.getByText("Tableau de bord")).toBeDefined());
    expect(screen.getByText("Dashboard Ventes").closest("a")).toHaveAttribute("href", "/dashboard/ventes");
    expect(screen.getByText("Dashboard Production").closest("a")).toHaveAttribute("href", "/dashboard/production");
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `npx vitest run tests/components/DashboardPage.test.tsx` (workdir: `frontend/`)
Expected: FAIL — "Dashboard Ventes" link not found (synthèse pas encore écrite)

- [ ] **Step 3: Rewrite the KPI grid + add link cards in `frontend/app/dashboard/page.tsx`**

3a. Supprimer les fetches et hooks devenus inutiles : `fetchCustomers`, `fetchProducts`, `fetchMaterials`, `fetchControls`, `fetchJournalEntries`, `fetchPlanning` et leurs `useApiList` (lignes 33-39, 44-64, 79-98, 104-118). Garder : `fetchOrders`, `fetchInvoices`, `fetchProductionOrders`, `fetchLettrageStats`.

3b. Supprimer les calculs devenus inutiles : `totalCustomers`, `totalTva` (garder `totalTva` ? Non — la synthèse garde CA, en attente, en retard, en production ; `totalTva`, `avgTicket`, `shippedOrders`, `annualBudget`, `planned`, `completedThisYear`, `totalLettrage`, `paidInvoices` sont supprimés sauf ceux utilisés par les alertes : `pendingOrders`, `overdueInvoices`, `inProduction`, `pendingLettrage`).

3c. Remplacer tout le `<div className="grid ...">` des 13 KpiCard (lignes 211-321) par :

```tsx
<div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
  <KpiCard title="Chiffre d'affaires" value={formatCurrency(totalRevenue)} subtitle={`${orders.length} commandes`} icon={<BadgePercent className="h-5 w-5" />} loading={ordersLoading} error={ordersError !== null} />
  <KpiCard title="Commandes en attente" value={pendingOrders} subtitle="brouillon / validée" icon={<Clock className="h-5 w-5" />} loading={ordersLoading} error={ordersError !== null} />
  <KpiCard title="Factures en retard" value={overdueInvoices} subtitle="impayées" icon={<FileWarning className="h-5 w-5" />} loading={invoicesLoading} error={invoicesError !== null} />
  <KpiCard title="En production" value={inProduction} subtitle={`sur ${productionOrders.length} OF`} icon={<Clock className="h-5 w-5" />} loading={productionOrdersLoading} error={productionOrdersError !== null} />
</div>

<div className="mt-6">
  <h2 className="mb-3 text-sm font-medium text-muted-foreground">Dashboards par module</h2>
  <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
    <Link href="/dashboard/ventes" className="flex items-center gap-3 rounded-lg border border-border bg-card p-4 transition-colors hover:border-brand hover:bg-brand/5">
      <ShoppingCart className="h-5 w-5 text-brand" />
      <span>
        <span className="block text-sm font-medium text-foreground">Dashboard Ventes</span>
        <span className="block text-xs text-muted-foreground">CA, commandes, pipeline</span>
      </span>
    </Link>
    <Link href="/dashboard/comptabilite" className="flex items-center gap-3 rounded-lg border border-border bg-card p-4 transition-colors hover:border-brand hover:bg-brand/5">
      <Folder className="h-5 w-5 text-brand" />
      <span>
        <span className="block text-sm font-medium text-foreground">Dashboard Comptabilité</span>
        <span className="block text-xs text-muted-foreground">TVA, impayés, lettrage</span>
      </span>
    </Link>
    <Link href="/dashboard/production" className="flex items-center gap-3 rounded-lg border border-border bg-card p-4 transition-colors hover:border-brand hover:bg-brand/5">
      <Package className="h-5 w-5 text-brand" />
      <span>
        <span className="block text-sm font-medium text-foreground">Dashboard Production</span>
        <span className="block text-xs text-muted-foreground">OF, avancement, quantités</span>
      </span>
    </Link>
  </div>
</div>
```

3d. Nettoyer les imports devenus inutiles (`referencesApi`, `qualityApi`, `accountingApi`, types `Customer`, `Product`, `RawMaterial`, `QualityControl`, `JournalEntry`, icônes `Users`, `Wheat`, `Calendar`, `Ban`, `UsersIcon`) — garder uniquement ce qui est encore référencé. Vérifier avec `npx tsc --noEmit` (les unused imports en `noUnusedLocals` ? — si le tsconfig est strict là-dessus, tsc les signalera ; sinon `npm run lint`).

3e. Garder inchangés : `PageHeader`, section Alertes, section Raccourcis, `shortcuts` + `usePermissions`.

- [ ] **Step 4: Run test to verify it passes**

Run: `npx vitest run tests/components/DashboardPage.test.tsx tests/components/DashboardSubpages.test.tsx tests/components/DashboardSidebar.test.tsx tests/lib/route-permissions.test.ts` (workdir: `frontend/`)
Expected: all passed

- [ ] **Step 5: Typecheck + build**

Run: `npx tsc --noEmit` (workdir: `frontend/`)
Expected: no output (clean)

Run: `npm run build 2>&1 | tail -5` (workdir: `frontend/`)
Expected: `✓ Compiled successfully`, `✓ Generating static pages`

- [ ] **Step 6: Commit**

```bash
git add frontend/app/dashboard/page.tsx frontend/tests/components/DashboardPage.test.tsx
git commit -m "feat(dashboard): synthese globale + cartes-liens vers dashboards modules"
```

---

### Task 7: Rebuild Docker + seed + vérification manuelle par rôle

Aucun code. Réout le symptôme d'origine (vieux build affiché à l'utilisateur).

- [ ] **Step 1: Rebuild et seed**

```bash
docker compose up -d --build app
docker compose exec app flask seed-demo
```

Expected: conteneur `app` healthy (`docker compose ps`), seed sans erreur.

- [ ] **Step 2: Matrice de vérification manuelle**

| Login | Attendu |
|-------|---------|
| `admin` / `Admin@123456` | Sous-menu : Vue globale, Ventes, Production (PAS Comptabilité — ségrégation voulue) |
| `commercial` / `Commercial@123456` | Vue globale + Ventes ; `/dashboard/comptabilite` redirige vers `/dashboard` |
| `comptable` / `Comptable@123456` | Vue globale + Comptabilité ; `/dashboard/production` redirige vers `/dashboard` |
| `resp_prod` / `Production@123456` | Vue globale + Production |

- [ ] **Step 3: Commit du plan (traçabilité)**

```bash
git add docs/superpowers/plans/2026-09-14-dashboards-ventes-compta-prod.md
git commit -m "docs(plan): dashboards ventes/compta/prod — plan implementation"
```

---

## Self-Review

- **Spec coverage :** §1 routes+menu+RBAC → Tasks 1-2 ; §2 contenu+dataflow (3 pages KPI+listes+alertes, synthèse) → Tasks 3-6 ; §3 erreurs/tests/mise en service → Task 6 (KpiCard loading/error, message vide) + Task 7 (rebuild+seed+matrice). Aucun gap.
- **Placeholder scan :** aucun TBD/TODO ; tous les blocs de code sont complets ; aucune référence à fonction non définie (`salesApi.getOrders`, `billingApi.getInvoices`, `getLettrageStats`, `accountingApi.getJournalEntries`, `productionApi.getOrders` existent et retournent `{ items, total }` — vérifié dans le code).
- **Type consistency :** `SalesOrder.reference: string`, `customer_name?: string`, `total_amount?: number` ; `Invoice.reference`, `due_date: string | null`, `tax_amount`, `total_amount` ; `ProductionOrder.reference`, `product_label?`, `qty_prevue`, `status` ; `LettrageStats` redéfini localement dans la page compta (mêmes 4 champs que `dashboard/page.tsx:65-72`). Statuts production `"en_production" | "planifie" | "valide"` repris de `dashboard/page.tsx:149-153`.
