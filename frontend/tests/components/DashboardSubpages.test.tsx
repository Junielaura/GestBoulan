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
