"use client";

import React from "react";
import { X } from "lucide-react";

import { CrudFormField, DocumentConfig, FormDialogState } from "@/services/crud/types";
import { Button } from "@/components/ui/button";
import { LineItemsEditor } from "./LineItemsEditor";
import { FormFieldInput } from "./FormFieldInput";

interface DocumentFormDialogProps<T> {
  state: FormDialogState<T>;
  title: string;
  headerFields: CrudFormField[];
  initialValues: Record<string, unknown>;
  document: DocumentConfig;
  onClose: () => void;
  onSubmit: (values: Record<string, unknown>) => Promise<void> | void;
  submitting?: boolean;
  error?: string | null;
}

export function DocumentFormDialog<T>({
  state,
  title,
  headerFields,
  initialValues,
  document,
  onClose,
  onSubmit,
  submitting = false,
  error,
}: DocumentFormDialogProps<T>) {
  const [values, setValues] = React.useState<Record<string, unknown>>(initialValues);
  const [localError, setLocalError] = React.useState<string | null>(null);

  if (!state.open) return null;

  const lines = document.getLines(values);
  const setLines = (newLines: Record<string, unknown>[]) => {
    document.setLines(values, newLines);
    setValues({ ...values });
  };

  const totals = document.computeTotals ? document.computeTotals(lines) : [];

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLocalError(null);
    try {
      await onSubmit(values);
    } catch (err) {
      setLocalError(err instanceof Error ? err.message : "Erreur lors de l'enregistrement");
    }
  };

  const set = (name: string, value: unknown) =>
    setValues((prev) => ({ ...prev, [name]: value }));

  const shownError = localError ?? error;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-sm">
      <div className="w-full max-w-3xl rounded-xl border border-border bg-card shadow-xl max-h-[90vh] flex flex-col">
        <div className="flex items-center justify-between border-b border-border px-6 py-4 flex-shrink-0">
          <h2 className="font-display text-lg font-semibold text-foreground">{title}</h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Fermer"
            className="inline-flex h-8 w-8 items-center justify-center rounded-md text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="flex-1 overflow-y-auto p-6 space-y-4" noValidate>
          {shownError && (
            <div
              role="alert"
              className="rounded-lg border border-destructive/30 bg-destructive/5 p-3 text-sm text-destructive"
            >
              {shownError}
            </div>
          )}

          <section className="space-y-4">
            <h3 className="font-medium text-foreground border-b border-border pb-2">{document.lineLabel}s</h3>
            {headerFields.map((field) => (
              <FormFieldInput key={field.name} field={field} value={values[field.name]} onChange={(v) => set(field.name, v)} useReference />
            ))}
          </section>

          <section className="space-y-4">
            <h3 className="font-medium text-foreground border-b border-border pb-2">Lignes ({document.lineLabel})</h3>
            <LineItemsEditor
              lines={lines}
              fields={document.lineFields}
              emptyLine={() => document.lineFields.reduce((acc, f) => ({ ...acc, [f.name]: f.kind === "number" || f.kind === "currency" ? 0 : f.kind === "checkbox" ? false : "" }), {})}
              onChange={setLines}
              computeTotals={document.computeTotals}
            />
            {totals.length > 0 && (
              <div className="bg-muted/30 rounded-lg p-3 space-y-1">
                {totals.map((total, i) => (
                  <div key={i} className="flex justify-between text-sm">
                    <span className="text-muted-foreground">{total.label}</span>
                    <span className="font-medium">{total.value.toLocaleString("fr-FR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</span>
                  </div>
                ))}
              </div>
            )}
          </section>

          <div className="flex justify-end gap-3 pt-2 border-t border-border">
            <Button type="button" variant="outline" onClick={onClose}>
              Annuler
            </Button>
            <Button type="submit" disabled={submitting}>
              {submitting ? "Enregistrement…" : "Enregistrer"}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}