import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { BackToHomeButton } from "@/components/shared/BackToHomeButton";

describe("BackToHomeButton", () => {
  it("rend un lien vers /dashboard avec le libellé attendu", () => {
    render(<BackToHomeButton />);
    const link = screen.getByRole("link", { name: /Retour à l'accueil/i });
    expect(link).toHaveAttribute("href", "/dashboard");
  });
});
