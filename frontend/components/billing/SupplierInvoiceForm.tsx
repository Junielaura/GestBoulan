"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

export interface SupplierInvoiceFormProps {
  suppliers: Array<{ id: number; name: string }>;
  onSubmit: (payload: {
    supplier_id: number;
    items: Array<{ description: string; quantity: number; unit_price: number }>;
  }) => Promise<void>;
  loading?: boolean;
  onClose?: () => void;
}

interface Line {
  description: string;
  quantity: string;
  unit_price: string;
}

export default function SupplierInvoiceForm({
  suppliers,
  onSubmit,
  loading = false,
  onClose,
}: SupplierInvoiceFormProps) {
  const [supplierId, setSupplierId] = useState<string>("");
  const [lines, setLines] = useState<Line[]>([{ description: "", quantity: "", unit_price: "" }]);

  const hasValidLine = lines.some(
    (l) => l.description.trim() !== "" && Number(l.quantity) > 0 && Number(l.unit_price) > 0
  );
  const canSubmit = supplierId !== "" && hasValidLine;

  const addLine = () =>
    setLines([...lines, { description: "", quantity: "", unit_price: "" }]);

  const updateLine = (idx: number, field: keyof Line, value: string) => {
    const next = [...lines];
    next[idx] = { ...next[idx], [field]: value };
    setLines(next);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!canSubmit || loading) return;
    const items = lines
      .filter((l) => l.description.trim() !== "" && Number(l.quantity) > 0 && Number(l.unit_price) > 0)
      .map((l) => ({
        description: l.description.trim(),
        quantity: Number(l.quantity),
        unit_price: Number(l.unit_price),
      }));
    if (items.length === 0) return;
    await onSubmit({ supplier_id: Number(supplierId), items });
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div className="space-y-1.5">
        <Label htmlFor="supplier">Fournisseur</Label>
        <select
          id="supplier"
          aria-label="Fournisseur"
          value={supplierId}
          onChange={(e) => setSupplierId(e.target.value)}
          disabled={loading}
          className="w-full rounded-md border border-border px-3 py-2 text-sm"
        >
          <option value="" disabled>
            Sélectionner un fournisseur
          </option>
          {suppliers.map((s) => (
            <option key={s.id} value={String(s.id)}>
              {s.name}
            </option>
          ))}
        </select>
      </div>

      <div className="space-y-2">
        {lines.map((line, idx) => (
          <div key={idx} className="flex items-end gap-2">
            <div className="flex-1 space-y-1.5">
              <Label>Description</Label>
              <Input
                aria-label="Description"
                value={line.description}
                onChange={(e) => updateLine(idx, "description", e.target.value)}
                disabled={loading}
              />
            </div>
            <div className="w-20 space-y-1.5">
              <Label>Quantité</Label>
              <Input
                aria-label="Quantité"
                type="number"
                min={0}
                value={line.quantity}
                onChange={(e) => updateLine(idx, "quantity", e.target.value)}
                disabled={loading}
              />
            </div>
            <div className="w-24 space-y-1.5">
              <Label>Prix unitaire</Label>
              <Input
                aria-label="Prix unitaire"
                type="number"
                min={0}
                step="0.01"
                value={line.unit_price}
                onChange={(e) => updateLine(idx, "unit_price", e.target.value)}
                disabled={loading}
              />
            </div>
          </div>
        ))}
      </div>

      <Button
        type="button"
        variant="outline"
        size="sm"
        onClick={addLine}
        disabled={loading}
      >
        Ajouter une ligne
      </Button>

      <div className="pt-2">
        <Button type="submit" disabled={!canSubmit || loading} data-testid="submit-button">
          {loading ? "Enregistrement..." : "Enregistrer"}
        </Button>
        <Button
          variant="outline"
          size="sm"
          onClick={onClose}
          disabled={loading}
        >
          Fermer
        </Button>
      </div>
    </form>
  );
}
