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
    // "Ventes" existe aussi comme entrée top-level (/sales/orders) : chercher parmi tous les matchs
    const hrefs = screen.getAllByText("Ventes").map((el) => el.closest("a")?.getAttribute("href"));
    expect(hrefs).toContain("/dashboard/ventes");
  });
  it("masque Comptabilité sans la permission", () => {
    mockAuth(["dashboard.read", "sales.read"]);
    render(<Sidebar />);
    fireEvent.click(screen.getByText("Tableau de bord"));
    expect(screen.queryByText("Comptabilité")).toBeNull();
  });
});
