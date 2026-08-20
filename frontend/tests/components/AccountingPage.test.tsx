import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { useAuth, type User } from "@/store/authStore";
import AccountingPage from "@/app/accounting/page";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  usePathname: () => "/accounting",
}));

function mockAuth(permissions: string[] = ["accounting.read"]) {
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

const accountsResponse = {
  ok: true,
  status: 200,
  json: async () => ({
    success: true,
    data: [
      {
        id: 1,
        code: "101",
        name: "Capital",
        account_type: "CAPITAUX_PROPRES",
        description: null,
        is_active: true,
        deactivated_at: null,
      },
    ],
  }),
};

const journalEntriesResponse = {
  ok: true,
  status: 200,
  json: async () => ({
    success: true,
    items: [
      {
        id: 1,
        entry_number: "EC-2026-0001",
        journal_id: 1,
        journal_code: "ACH",
        fiscal_year_id: 1,
        accounting_period_id: 1,
        description: "Facture fournisseur",
        reference: "SUP-1",
        entry_date: "2026-08-10",
        status: "postee",
        total_debit: 120.0,
        total_credit: 0,
        created_by_user_id: 1,
        posted_at: "2026-08-10T10:00:00",
        created_at: "2026-08-10T09:00:00",
        lines: [],
      },
    ],
    total: 1,
    page: 1,
    limit: 100,
  }),
};

const reverse409Response = {
  ok: false,
  status: 409,
  json: async () => ({
    success: false,
    error: {
      code: "ALREADY_REVERSED",
      message: "Cette écriture a déjà été contre-passée.",
    },
  }),
};

function routeFetch(reverseResponse?: typeof reverse409Response) {
  return vi.fn().mockImplementation((url: string) => {
    const u = String(url);
    if (u.includes("/accounting/accounts")) {
      return Promise.resolve(accountsResponse);
    }
    if (u.includes("/accounting/journal-entries/")) {
      return Promise.resolve(reverseResponse ?? {
        ok: true,
        status: 201,
        json: async () => ({
          success: true,
          data: {
            id: 2,
            entry_number: "EC-2026-0002",
            journal_id: 1,
            journal_code: "ACH",
            fiscal_year_id: 1,
            accounting_period_id: 1,
            description: "Nouvelle écriture",
            reference: "SUP-2",
            entry_date: "2026-08-11",
            status: "postee",
            total_debit: 50,
            total_credit: 0,
            created_by_user_id: 1,
            posted_at: "2026-08-11T10:00:00",
            created_at: "2026-08-11T09:00:00",
            lines: [],
          },
        }),
      });
    }
    return Promise.resolve(journalEntriesResponse);
  });
}

describe("AccountingPage", () => {
  it("affiche l'onglet Écritures et les écritures postées", async () => {
    mockAuth(["accounting.read"]);
    vi.stubGlobal("fetch", routeFetch());

    render(<AccountingPage />);

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Comptabilité" })).toBeInTheDocument();
    });

    // Tabs
    const tabButtons = screen.getAllByRole("button", {
      name: /^(Plan comptable|Balance|Écritures)$/,
    });
    expect(tabButtons).toHaveLength(3);

    // Find "Écritures" tab and click
    const ecrituresTab = tabButtons.find((btn) => btn.textContent?.includes("Écritures"))!;
    expect(ecrituresTab).toBeInTheDocument();
    fireEvent.click(ecrituresTab);

    // Display entries
    await waitFor(() => {
      expect(screen.getByText("EC-2026-0001")).toBeInTheDocument();
      expect(screen.getByText("Postee")).toBeInTheDocument();
    });
  });

  it("montre bouton contre-passation sur écritures postées et gère 409", async () => {
    mockAuth(["accounting.read"]);
    vi.stubGlobal("fetch", routeFetch(reverse409Response));

    render(<AccountingPage />);

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Comptabilité" })).toBeInTheDocument();
    });

    // Open Écritures tab
    const tabButtons = screen.getAllByRole("button", {
      name: /^(Plan comptable|Balance|Écritures)$/,
    });
    const ecrituresTab = tabButtons.find((btn) => btn.textContent?.includes("Écritures"))!;
    fireEvent.click(ecrituresTab);

    // Row actions menu for the posted entry
    await waitFor(() => {
      expect(screen.getAllByRole("button", { name: "Actions" }).length).toBeGreaterThan(0);
    });
    fireEvent.click(screen.getAllByRole("button", { name: "Actions" })[0]);
    fireEvent.click(screen.getByRole("button", { name: "Contre-passer" }));

    await waitFor(() => {
      expect(screen.getByText("ALREADY_REVERSED")).toBeInTheDocument();
      expect(screen.getByText("Cette écriture a déjà été contre-passée.")).toBeInTheDocument();
    });

    vi.unstubAllGlobals();
  });
});