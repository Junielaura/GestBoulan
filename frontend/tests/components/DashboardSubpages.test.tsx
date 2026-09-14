import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { useAuth, type User } from "@/store/authStore";
import VentesPage from "@/app/dashboard/ventes/page";
import ComptaPage from "@/app/dashboard/comptabilite/page";
import ProductionPage from "@/app/dashboard/production/page";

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
    await waitFor(() => expect(screen.getByText("CMD-001")).toBeDefined());
    await waitFor(() => expect(screen.getByText("Client A")).toBeDefined());
  });
  it("rend null sans la permission sales.read", async () => {
    mockAuth(["dashboard.read"]);
    const { container } = render(<VentesPage />);
    await waitFor(() => expect(container.firstChild).toBeNull());
  });
});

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
    await waitFor(() => expect(screen.getByText("FAC-001")).toBeDefined());
  });
  it("rend null sans la permission accounting.read", async () => {
    mockAuth(["dashboard.read"]);
    const { container } = render(<ComptaPage />);
    await waitFor(() => expect(container.firstChild).toBeNull());
  });
});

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
    await waitFor(() => expect(screen.getByText("OF-001")).toBeDefined());
    await waitFor(() => expect(screen.getByText("Pain classique")).toBeDefined());
  });
  it("rend null sans la permission production.read", async () => {
    mockAuth(["dashboard.read"]);
    const { container } = render(<ProductionPage />);
    await waitFor(() => expect(container.firstChild).toBeNull());
  });
});
