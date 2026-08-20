import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { DocumentFormDialog } from "@/components/shared/DocumentFormDialog";
import type { CrudFormField, DocumentConfig } from "@/services/crud/types";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  usePathname: () => "/",
}));

const headerFields: CrudFormField[] = [
  { name: "supplier_id", label: "Fournisseur", kind: "select", options: [{ value: 1, label: "Fournisseur A" }], required: true },
  { name: "comment", label: "Commentaire", kind: "textarea" },
];

const lineFields: CrudFormField[] = [
  { name: "product_id", label: "Produit", kind: "select", options: [{ value: 1, label: "Produit A" }], required: true },
  { name: "quantity", label: "Qté", kind: "number", min: 1, required: true },
  { name: "unit_price", label: "Prix", kind: "currency", min: 0, required: true },
];

const documentConfig: DocumentConfig = {
  lineLabel: "Ligne",
  lineFields,
  getLines: (values) => (values.items as Record<string, unknown>[]) ?? [],
  setLines: (values, lines) => { values.items = lines; },
  computeTotals: (lines) => [
    { label: "Total HT", value: lines.reduce((sum, l) => sum + (l.unit_price as number) * (l.quantity as number), 0) },
  ],
};

const initialValues = { supplier_id: 1, comment: "", items: [] as Record<string, unknown>[] };

describe("DocumentFormDialog", () => {
  it("rend les champs en-tête + la grille lignes", () => {
    render(
      <DocumentFormDialog<{ id: number }>
        state={{ open: true, mode: "create" }}
        title="Nouvelle commande"
        headerFields={headerFields}
        initialValues={initialValues}
        document={documentConfig}
        onClose={vi.fn()}
        onSubmit={vi.fn()}
      />
    );

    expect(screen.getByLabelText(/Fournisseur/)).toBeInTheDocument();
    expect(screen.getByLabelText(/Commentaire/)).toBeInTheDocument();
    expect(screen.getByText("Lignes (Ligne)")).toBeInTheDocument();
  });

  it("ajoute une ligne et vérifie que onSubmit reçoit items bien formées", async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined);
    const onClose = vi.fn();

    render(
      <DocumentFormDialog<{ id: number }>
        state={{ open: true, mode: "create" }}
        title="Nouvelle commande"
        headerFields={headerFields}
        initialValues={initialValues}
        document={documentConfig}
        onClose={onClose}
        onSubmit={onSubmit}
      />
    );

    // Add a line
    fireEvent.click(screen.getByText("Ajouter une ligne"));

    await waitFor(() => {
      expect(screen.getByLabelText(/Produit/)).toBeInTheDocument();
      expect(screen.getByLabelText(/Qté/)).toBeInTheDocument();
      expect(screen.getByLabelText(/Prix/)).toBeInTheDocument();
    });

    // Submit
    fireEvent.click(screen.getByText("Enregistrer"));

    await waitFor(() => expect(onSubmit).toHaveBeenCalled());

    const submitted = onSubmit.mock.calls[0][0];
    expect(submitted).toHaveProperty("items");
    expect(Array.isArray(submitted.items)).toBe(true);
    expect(submitted.items.length).toBe(1);
  });

  it("affiche le total calculé", async () => {
    const valuesWithLine = { ...initialValues, items: [{ product_id: 1, quantity: 2, unit_price: 100 }] };

    render(
      <DocumentFormDialog<{ id: number }>
        state={{ open: true, mode: "create" }}
        title="Nouvelle commande"
        headerFields={headerFields}
        initialValues={valuesWithLine}
        document={documentConfig}
        onClose={vi.fn()}
        onSubmit={vi.fn()}
      />
    );

    await waitFor(() => {
      expect(screen.getByText("Total HT")).toBeInTheDocument();
      expect(screen.getByText("200,00")).toBeInTheDocument();
    });
  });

  it("affiche l'erreur inline", () => {
    render(
      <DocumentFormDialog<{ id: number }>
        state={{ open: true, mode: "create" }}
        title="Nouvelle commande"
        headerFields={headerFields}
        initialValues={initialValues}
        document={documentConfig}
        onClose={vi.fn()}
        onSubmit={vi.fn()}
        error="Erreur de validation"
      />
    );

    expect(screen.getByText("Erreur de validation")).toBeInTheDocument();
  });
});