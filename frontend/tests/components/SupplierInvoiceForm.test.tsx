import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import SupplierInvoiceForm from "@/components/billing/SupplierInvoiceForm";

describe("SupplierInvoiceForm", () => {
  const suppliers = [
    { id: 1, name: "Moulin Pain" },
    { id: 7, name: "Farine SARL" },
  ];

  function firstRowInputs() {
    return {
      description: screen.getAllByLabelText("Description")[0] as HTMLInputElement,
      quantity: screen.getAllByLabelText("Quantité")[0] as HTMLInputElement,
      unitPrice: screen.getAllByLabelText("Prix unitaire")[0] as HTMLInputElement,
    };
  }

  it("désactive le submit tant que supplier_id est vide ou items vide", async () => {
    const onSubmit = vi.fn();
    render(<SupplierInvoiceForm suppliers={suppliers} onSubmit={onSubmit} />);

    const submit = screen.getByTestId("submit-button");
    expect(submit).toBeDisabled();

    fireEvent.change(screen.getByLabelText("Fournisseur"), { target: { value: "1" } });
    expect(submit).toBeDisabled();

    fireEvent.click(screen.getByRole("button", { name: "Ajouter une ligne" }));

    const { description, quantity, unitPrice } = firstRowInputs();
    fireEvent.change(description, { target: { value: "Farine" } });
    fireEvent.change(quantity, { target: { value: "10" } });
    fireEvent.change(unitPrice, { target: { value: "2" } });

    await waitFor(() => {
      expect(submit).not.toBeDisabled();
    });
  });

  it("est désactivé et affiche 'Enregistrement...' pendant le chargement", async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined);
    render(<SupplierInvoiceForm suppliers={suppliers} onSubmit={onSubmit} loading />);

    fireEvent.change(screen.getByLabelText("Fournisseur"), { target: { value: "7" } });
    fireEvent.click(screen.getByRole("button", { name: "Ajouter une ligne" }));

    const { description, quantity, unitPrice } = firstRowInputs();
    fireEvent.change(description, { target: { value: "Farine T65" } });
    fireEvent.change(quantity, { target: { value: "50" } });
    fireEvent.change(unitPrice, { target: { value: "3.5" } });

    const submit = screen.getByTestId("submit-button");
    expect(submit).toBeDisabled();
    expect(submit).toHaveTextContent("Enregistrement...");
  });

  it("appelle onSubmit avec le bon payload quand le formulaire est valide", async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined);
    const { container } = render(<SupplierInvoiceForm suppliers={suppliers} onSubmit={onSubmit} />);

    fireEvent.change(screen.getByLabelText("Fournisseur"), { target: { value: "7" } });
    fireEvent.click(screen.getByRole("button", { name: "Ajouter une ligne" }));

    const { description, quantity, unitPrice } = firstRowInputs();
    fireEvent.change(description, { target: { value: "Farine T65" } });
    fireEvent.change(quantity, { target: { value: "50" } });
    fireEvent.change(unitPrice, { target: { value: "3.5" } });

    const submit = screen.getByTestId("submit-button");
    await waitFor(() => {
      expect(submit).not.toBeDisabled();
    });
    fireEvent.submit(container.querySelector("form")!);

    await waitFor(() => {
      expect(onSubmit).toHaveBeenCalledWith({
        supplier_id: 7,
        items: [{ description: "Farine T65", quantity: 50, unit_price: 3.5 }],
      });
    });
  });
});
