import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { describe, expect, it, vi, beforeEach } from "vitest";

import { useAuth, type User } from "@/store/authStore";
import { UserMenu } from "@/components/layout/UserMenu";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

vi.mock("@/lib/http", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/http")>()),
  logout: vi.fn(async () => {}),
}));

const mockUser: User = {
  id: 1,
  username: "m.dupont",
  email: "marie.dupont@gestboulan.fr",
  full_name: "Marie Dupont",
  roles: ["RESPONSABLE_QUALITE"],
  permissions: ["quality.read"],
  is_active: true,
  last_login_at: null,
  created_at: null,
};

describe("UserMenu", () => {
  beforeEach(() => {
    useAuth.setState({
      user: mockUser,
      isAuthenticated: true,
      isLoading: false,
      error: null,
    });
  });

  it("affiche les initiales de l'utilisateur et son rôle", () => {
    render(<UserMenu />);
    expect(screen.getByText("MD")).toBeInTheDocument();
    expect(screen.getByText("Responsable qualité")).toBeInTheDocument();
  });

  it("ouvre le menu et expose le profil, l'apparence et la déconnexion", async () => {
    render(<UserMenu />);
    fireEvent.click(screen.getByRole("button", { name: /Menu du compte/i }));

    expect(await screen.findByText("Mon compte")).toBeInTheDocument();
    expect(screen.getByText("marie.dupont@gestboulan.fr")).toBeInTheDocument();
    expect(screen.getByText("Déconnexion")).toBeInTheDocument();
    expect(screen.getByLabelText(/Apparence|thème/i)).toBeInTheDocument();
  });

  it("ouvre le profil sans déconnecter l'utilisateur", async () => {
    render(<UserMenu />);
    fireEvent.click(screen.getByRole("button", { name: /Menu du compte/i }));
    const accountItem = await screen.findByRole("menuitem", { name: /Mon compte/i });
    fireEvent.click(accountItem);
    expect(useAuth.getState().user).not.toBeNull();
  });

  it("propose la déconnexion", async () => {
    render(<UserMenu />);
    fireEvent.click(screen.getByRole("button", { name: /Menu du compte/i }));
    const logoutItem = await screen.findByRole("menuitem", { name: /Déconnexion/i });
    expect(logoutItem).toBeInTheDocument();
  });
});
