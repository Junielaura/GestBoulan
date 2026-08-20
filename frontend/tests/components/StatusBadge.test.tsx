import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StatusBadge } from "@/components/shared/StatusBadge";

describe("StatusBadge", () => {
  it("affiche un statut textuel humanisé", () => {
    render(<StatusBadge status="en_cours" />);
    expect(screen.getByText("En Cours")).toBeInTheDocument();
  });

  it("ne plante pas si le statut n'est pas une chaîne", () => {
    expect(() => render(<StatusBadge status={null as unknown as string} />)).not.toThrow();
    expect(() => render(<StatusBadge status={undefined as unknown as string} />)).not.toThrow();
    expect(() => render(<StatusBadge status={42 as unknown as string} />)).not.toThrow();
  });
});
