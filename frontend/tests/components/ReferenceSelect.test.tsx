import { render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ReferenceSelect } from "@/components/shared/ReferenceSelect";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  usePathname: () => "/",
}));

vi.mock("@/lib/http", () => ({
  apiFetch: vi.fn(),
}));

import { apiFetch } from "@/lib/http";

describe("ReferenceSelect", () => {
  beforeEach(() => {
    vi.resetAllMocks();
  });
it("charge /sales/customers (réponse paginée) et affiche les options", async () => {
    vi.mocked(apiFetch).mockResolvedValue({
      success: true,
      data: {
        items: [
          { id: 1, label: "Client A", code: "CLI-001", is_active: true },
          { id: 2, label: "Client B", code: "CLI-002", is_active: true },
        ],
      },
    });

    render(<ReferenceSelect source="customers" value={null} onChange={vi.fn()} />);

    await waitFor(() => {
      expect(screen.getByText("CLI-001 — Client A")).toBeInTheDocument();
      expect(screen.getByText("CLI-002 — Client B")).toBeInTheDocument();
    });
  });

  it("charge /accounting/accounts (réponse tableau brut) et affiche les options", async () => {
    vi.mocked(apiFetch).mockResolvedValue({
      success: true,
      data: [
        { id: 1, label: "Compte 101", code: "101", is_active: true },
        { id: 2, label: "Compte 601", code: "601", is_active: true },
      ],
    });

    render(<ReferenceSelect source="accounts" value={null} onChange={vi.fn()} />);

    await waitFor(() => {
      expect(screen.getByText("101 — Compte 101")).toBeInTheDocument();
      expect(screen.getByText("601 — Compte 601")).toBeInTheDocument();
    });
  });

  it("filtre les entités inactives par défaut", async () => {
    vi.mocked(apiFetch).mockResolvedValue({
      success: true,
      data: {
        items: [
          { id: 1, label: "Actif", code: "A", is_active: true },
          { id: 2, label: "Inactif", code: "I", is_active: false },
        ],
      },
    });

    render(<ReferenceSelect source="customers" value={null} onChange={vi.fn()} />);
    console.error("MOCK CALLS:", vi.mocked(apiFetch).mock.calls);

    await waitFor(() => {
      expect(screen.getByText("A — Actif")).toBeInTheDocument();
      expect(screen.queryByText("I — Inactif")).not.toBeInTheDocument();
    });
  });

  it("includeInactive=true expose aussi les archivées", async () => {
    vi.mocked(apiFetch).mockResolvedValue({
      success: true,
      data: {
        items: [
          { id: 1, label: "Actif", code: "A", is_active: true },
          { id: 2, label: "Inactif", code: "I", is_active: false },
        ],
      },
    });

    render(<ReferenceSelect source="customers" value={null} onChange={vi.fn()} includeInactive />);

    await waitFor(() => {
      expect(screen.getByText("A — Actif")).toBeInTheDocument();
      expect(screen.getByText("I — Inactif (archivé)")).toBeInTheDocument();
    });
  });
});