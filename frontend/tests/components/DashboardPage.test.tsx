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
        permissions: ["dashboard.read", "sales.read", "production.read", "accounting.read"],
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
    await waitFor(() => expect(screen.getByRole("heading", { name: "Tableau de bord" })).toBeDefined());
    expect(screen.getByText("Dashboard Ventes").closest("a")).toHaveAttribute("href", "/dashboard/ventes");
    expect(screen.getByText("Dashboard Comptabilité").closest("a")).toHaveAttribute("href", "/dashboard/comptabilite");
    expect(screen.getByText("Dashboard Production").closest("a")).toHaveAttribute("href", "/dashboard/production");
  });
});
