"use client";

import React from "react";
import { X } from "lucide-react";

import { CrudFormField } from "@/services/crud/types";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { FormFieldInput } from "./FormFieldInput";

export interface FormDialogState<T> {
  open: boolean;
  mode: "create" | "edit";
  row?: T;
}

interface FormDialogProps<T> {
  state: FormDialogState<T>;
  title: string;
  fields: CrudFormField[];
  /** Valeurs initiales du formulaire */
  initialValues: Record<string, unknown>;
  onClose: () => void;
  onSubmit: (values: Record<string, unknown>) => Promise<void> | void;
  submitting?: boolean;
  error?: string | null;
  isSubmitting?: boolean;
}

export function FormDialog<T>({
  state,
  title,
  fields,
  initialValues,
  onClose,
  onSubmit,
  submitting = false,
  error,
  isSubmitting,
}: FormDialogProps<T>) {
  const [values, setValues] = React.useState<Record<string, unknown>>(initialValues);
  const [localError, setLocalError] = React.useState<string | null>(null);

  if (!state.open) return null;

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
      <div className="w-full max-w-lg rounded-xl border border-border bg-card shadow-xl">
        <div className="flex items-center justify-between border-b border-border px-6 py-4">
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

        <form onSubmit={handleSubmit} className="space-y-4 px-6 py-5" noValidate>
          {shownError && (
            <div
              role="alert"
              className="rounded-lg border border-destructive/30 bg-destructive/5 p-3 text-sm text-destructive"
            >
              {shownError}
            </div>
          )}

          {fields.map((field) => (
            <FormFieldInput key={field.name} field={field} value={values[field.name]} onChange={(v) => set(field.name, v)} />
          ))}

          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="outline" onClick={onClose}>
              Annuler
            </Button>
            <Button type="submit" disabled={submitting || isSubmitting}>
              {submitting || isSubmitting ? "Enregistrement…" : "Enregistrer"}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}
