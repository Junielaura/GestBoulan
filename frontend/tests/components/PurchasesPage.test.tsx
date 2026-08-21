import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { Provider } from "react-redux";

import { useAuth, type User } from "@/store/authStore";
import { makeStore } from "@/services/store";
import PurchasesPage from "@/app/purchases/page";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  usePathname: () => "/purchases",
}));

function mockResponse(body: unknown, ok = true, status = 200) {
  const r = {
    ok,
    status,
    json: async () => body,
    text: async () => JSON.stringify(body),
    clone: () => r,
    headers: new Map(),
  };
  return r as unknown as Response;
}

function routeFetch(handler: (url: string) => Response) {
  return vi.fn().mockImplementation((url: string | Request) => {
    const u = url instanceof Request ? url.url : String(url);
    return Promise.resolve(handler(u));
  });
}

function mockAuth(permissions: string[] = ["supplier.read", "purchase.read"]) {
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
    } satisfies User,
    isAuthenticated: true,
    isLoading: false,
    error: null,
  });
}

describe("PurchasesPage", () => {
  it("affiche les onglets Fournisseurs et Commandes fournisseurs", async () => {
    mockAuth();
    vi.stubGlobal(
      "fetch",
      routeFetch((u) => {
        if (u.includes("/audit")) return mockResponse({ items: [] });
        return mockResponse({ items: [], total: 0, page: 1, limit: 10 });
      })
    );

    render(
      <Provider store={makeStore()}>
        <PurchasesPage />
      </Provider>
    );

    await waitFor(() => {
      expect(screen.getByText("Fournisseurs")).toBeInTheDocument();
    });
    expect(screen.getAllByText("Commandes fournisseurs").length).toBeGreaterThan(0);
    vi.unstubAllGlobals();
  });

  it("n'écrase pas la page quand l'API renvoie 401 (pas de crash)", async () => {
    const errors: unknown[] = [];
    const spy = vi.spyOn(console, "error").mockImplementation((...a) => errors.push(a));

    mockAuth();
    vi.stubGlobal(
      "fetch",
      routeFetch(() =>
        mockResponse({ error: { message: "Non authentifié." } }, false, 401)
      )
    );

    render(
      <Provider store={makeStore()}>
        <PurchasesPage />
      </Provider>
    );

    // La page reste affichée (onglets présents) au lieu de planter.
    await waitFor(() => {
      expect(screen.getByText("Fournisseurs")).toBeInTheDocument();
    });
    // Et un message d'erreur lisible est affiché (pas un objet).
    await waitFor(() => {
      expect(screen.getByText("Non authentifié.")).toBeInTheDocument();
    });

    spy.mockRestore();
    vi.unstubAllGlobals();

    // Aucune erreur React liée au rendu d'un objet dans un <p>.
    const renderCrashes = errors.filter((e) =>
      JSON.stringify(e).includes("error occurred in the")
    );
    expect(renderCrashes).toEqual([]);
  });

  it("redirige vers /auth/login si l'utilisateur n'est pas authentifié", async () => {
    useAuth.setState({
      user: null,
      isAuthenticated: false,
      isLoading: false,
      error: null,
    });
    vi.stubGlobal(
      "fetch",
      routeFetch(() => mockResponse({ items: [], total: 0, page: 1, limit: 10 }))
    );

    const { container } = render(
      <Provider store={makeStore()}>
        <PurchasesPage />
      </Provider>
    );

    // La page ne rend rien (guard) tant que l'utilisateur n'est pas connecté.
    expect(screen.queryByText("Fournisseurs")).toBeNull();
    expect(container).toBeEmptyDOMElement();

    vi.unstubAllGlobals();
  });
});
