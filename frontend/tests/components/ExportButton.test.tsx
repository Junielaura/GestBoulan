import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";

import { ExportButton } from "@/components/shared/ExportButton";

describe("ExportButton", () => {
  beforeEach(() => {
    if (!("createObjectURL" in URL)) {
      Object.defineProperty(URL, "createObjectURL", {
        value: vi.fn(() => "blob:mock-url"),
        writable: true,
      });
    } else {
      vi.spyOn(URL, "createObjectURL").mockReturnValue("blob:mock-url");
    }
    if (!("revokeObjectURL" in URL)) {
      Object.defineProperty(URL, "revokeObjectURL", {
        value: vi.fn(),
        writable: true,
      });
    } else {
      vi.spyOn(URL, "revokeObjectURL").mockImplementation(() => undefined);
    }
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("génère un CSV avec en-tête et lignes dès le clic", () => {
    const capturedBlobs: Blob[] = [];
    const originalBlob = global.Blob;
    global.Blob = vi.fn((parts: BlobPart[], options?: BlobPropertyBag) => {
      const b = new originalBlob(parts, options);
      capturedBlobs.push(b);
      return b;
    }) as unknown as typeof Blob;

    const clickSpy = vi
      .spyOn(HTMLAnchorElement.prototype, "click")
      .mockImplementation(() => undefined);

    render(
      <ExportButton
        filename="produits.csv"
        columns={[
          { header: "Référence", key: "reference" },
          { header: "Libellé", key: "label" },
        ]}
        data={[
          { reference: "P-001", label: "Baguette" },
          { reference: "P-002", label: "Croissant, beurre" },
        ]}
      />
    );

    fireEvent.click(screen.getByRole("button", { name: /exporter/i }));

    expect(capturedBlobs.length).toBe(1);
    expect(clickSpy).toHaveBeenCalledTimes(1);

    global.Blob = originalBlob;
  });

  it("échappe les valeurs contenant des séparateurs CSV", async () => {
    let captured = "";
    const originalBlob = global.Blob;
    global.Blob = vi.fn((parts: BlobPart[]) => {
      const chunk = Array.isArray(parts) ? parts : [parts];
      captured = chunk.map((p) => String(p)).join("");
      return new originalBlob(parts);
    }) as unknown as typeof Blob;

    render(
      <ExportButton
        filename="x.csv"
        columns={[{ header: "Libellé", key: "label" }]}
        data={[{ label: 'Pain "tradition"' }, { label: "Croissant\nbeurre" }]}
      />
    );

    fireEvent.click(screen.getByRole("button", { name: /exporter/i }));

    expect(captured).toContain("Libellé");
    expect(captured).toContain('"Pain ""tradition"""');
    expect(captured).toContain('"Croissant\nbeurre"');

    global.Blob = originalBlob;
  });

  it("désactive le bouton quand la liste est vide", () => {
    render(
      <ExportButton filename="x.csv" columns={[{ header: "x", key: "x" }]} data={[]} />
    );
    expect(screen.getByRole("button")).toBeDisabled();
  });
});
