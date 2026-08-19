import { afterEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";

import { FormDialog } from "@/components/shared/FormDialog";
import type { CrudFormField } from "@/services/crud/types";

const fields: CrudFormField[] = [
  { name: "label", label: "Libellé", kind: "text", required: true },
  { name: "code", label: "Code", kind: "text", required: true },
  { name: "is_active", label: "Actif", kind: "checkbox" },
];

describe("FormDialog", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("ne rend rien quand la modale est fermée", () => {
    const { container } = render(
      <FormDialog
        state={{ open: false, mode: "create" }}
        title="Test"
        fields={fields}
        initialValues={{ label: "", code: "", is_active: true }}
        onClose={() => undefined}
        onSubmit={() => Promise.resolve()}
      />
    );
    expect(container).toBeEmptyDOMElement();
  });

  it("soumet les valeurs éditées au onSubmit", async () => {
    const onSubmit = vi.fn(() => Promise.resolve());
    render(
      <FormDialog
        state={{ open: true, mode: "create" }}
        title="Nouveau produit"
        fields={fields}
        initialValues={{ label: "Baguette", code: "P-001", is_active: true }}
        onClose={() => undefined}
        onSubmit={onSubmit}
      />
    );

    fireEvent.click(screen.getByRole("button", { name: /enregistrer/i }));
    expect(onSubmit).toHaveBeenCalledTimes(1);
    expect(onSubmit).toHaveBeenCalledWith(
      expect.objectContaining({ label: "Baguette", code: "P-001", is_active: true })
    );
  });

  it("affiche le message d'erreur fourni par le parent", () => {
    render(
      <FormDialog
        state={{ open: true, mode: "create" }}
        title="Nouveau produit"
        fields={fields}
        initialValues={{ label: "", code: "", is_active: true }}
        onClose={() => undefined}
        onSubmit={() => Promise.resolve()}
        error="Cette fiche a été modifiée par un autre utilisateur."
      />
    );
    expect(screen.getByRole("alert")).toHaveTextContent(
      /fiche a été modifiée/i
    );
  });

  it("convertit le toggle checkbox", () => {
    render(
      <FormDialog
        state={{ open: true, mode: "create" }}
        title="Nouveau produit"
        fields={fields}
        initialValues={{ label: "Baguette", code: "P-001", is_active: false }}
        onClose={() => undefined}
        onSubmit={() => Promise.resolve()}
      />
    );
    const checkbox = screen.getByRole("checkbox") as HTMLInputElement;
    expect(checkbox.checked).toBe(false);
    fireEvent.click(checkbox);
    expect(checkbox.checked).toBe(true);
  });
});
