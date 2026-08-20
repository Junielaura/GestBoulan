import { render, screen, fireEvent } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { LineItemsEditor } from "@/components/shared/LineItemsEditor";
import type { CrudFormField } from "@/services/crud/types";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  usePathname: () => "/",
}));

const baseFields: CrudFormField[] = [
  { name: "product_id", label: "Produit", kind: "select", options: [{ value: 1, label: "Produit A" }, { value: 2, label: "Produit B" }], required: true },
  { name: "quantity", label: "Qté", kind: "number", min: 1, required: true },
  { name: "unit_price", label: "Prix", kind: "currency", min: 0, required: true },
];

const emptyLine = () => ({ product_id: null, quantity: 1, unit_price: 0 });

describe("LineItemsEditor", () => {
  it("affiche une ligne vide initiale", () => {
    render(<LineItemsEditor lines={[]} fields={baseFields} emptyLine={emptyLine} onChange={vi.fn()} />);
    expect(screen.getByText(/Aucune ligne/)).toBeInTheDocument();
  });

  it("« Ajouter une ligne » ajoute une ligne", () => {
    const onChange = vi.fn();
    render(<LineItemsEditor lines={[]} fields={baseFields} emptyLine={emptyLine} onChange={onChange} />);

    fireEvent.click(screen.getByText("Ajouter une ligne"));

    expect(onChange).toHaveBeenCalledWith([emptyLine()]);
  });

  it("retirer supprime la ligne", () => {
    const onChange = vi.fn();
    const initialLines = [emptyLine(), emptyLine()];
    render(<LineItemsEditor lines={initialLines} fields={baseFields} emptyLine={emptyLine} onChange={onChange} />);

    const removeButtons = screen.getAllByLabelText("Supprimer la ligne");
    expect(removeButtons).toHaveLength(2);

    fireEvent.click(removeButtons[0]);

    expect(onChange).toHaveBeenCalledWith([initialLines[1]]);
  });

  it("computeTotals affiche la somme", () => {
    const computeTotals = vi.fn((lines: Record<string, unknown>[]) => [
      { label: "Total HT", value: lines.reduce((sum: number, l: Record<string, unknown>) => sum + (l.unit_price as number) * (l.quantity as number), 0) },
    ]);

    const linesWithValues = [
      { product_id: 1, quantity: 2, unit_price: 100 },
      { product_id: 2, quantity: 1, unit_price: 50 },
    ];

    render(<LineItemsEditor lines={linesWithValues} fields={baseFields} emptyLine={emptyLine} onChange={vi.fn()} computeTotals={computeTotals} />);

    expect(screen.getByText("Total HT : 250,00")).toBeInTheDocument();
  });

  it("modification d'une valeur met à jour onChange", () => {
    const onChange = vi.fn();
    const initialLines = [{ product_id: 1, quantity: 1, unit_price: 100 }];
    render(<LineItemsEditor lines={initialLines} fields={baseFields} emptyLine={emptyLine} onChange={onChange} />);

    const quantityInput = screen.getByLabelText(/Qté/);
    fireEvent.change(quantityInput, { target: { value: "3" } });

    expect(onChange).toHaveBeenCalledWith([{ product_id: 1, quantity: 3, unit_price: 100 }]);
  });
});