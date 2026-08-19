import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  usePathname: () => "/billing/payments",
}));

import { useAuth } from "@/store/authStore";
import PaymentsPage from "@/app/billing/payments/page";

function mockAuth(permissions: string[] = ["payment.read"]) {
  useAuth.setState({
    user: {
      id: 1,
      username: "tester",
      email: "test@test.com",
      full_name: "Test User",
      is_active: true,
      roles: ["admin"],
      permissions,
      last_login_at: null,
      created_at: null,
    },
    isAuthenticated: true,
    isLoading: false,
    error: null,
  } as any);
}

describe("PaymentsPage", () => {
  it("affiche la liste des paiements depuis l'API", async () => {
    mockAuth(["payment.read"]);
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        status: 200,
        json: async () => ({
          success: true,
          items: [
            {
              id: 1,
              reference: "PAY-001",
              invoice_id: 42,
              payment_method_id: 1,
              amount: 1250.5,
              payment_date: "2026-08-10",
              transaction_id: "TX-1",
              notes: null,
            },
            {
              id: 2,
              reference: "PAY-002",
              invoice_id: 43,
              payment_method_id: 1,
              amount: 999.0,
              payment_date: "2026-08-11",
              transaction_id: null,
              notes: "OK",
            },
          ],
          total: 2,
          page: 1,
          limit: 100,
        }),
      } as any)
    );

    render(<PaymentsPage />);

    await waitFor(() => {
      expect(screen.getByText("Paiements")).toBeInTheDocument();
      expect(screen.getByText("PAY-001")).toBeInTheDocument();
      expect(screen.getByText("PAY-002")).toBeInTheDocument();
    });

    vi.unstubAllGlobals();
  });

  it("n'affiche rien tant que l'autorisation n'est pas vérifiée", async () => {
    mockAuth([]);
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        status: 200,
        json: async () => ({ success: true, items: [], total: 0, page: 1, limit: 100 }),
      } as any)
    );

    const { container } = render(<PaymentsPage />);
    expect(container).toBeEmptyDOMElement();

    vi.unstubAllGlobals();
  });
});
