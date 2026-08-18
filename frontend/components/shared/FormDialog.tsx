"use client";

import React from "react";
import { X } from "lucide-react";

import { CrudFormField } from "@/services/crud/types";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { cn } from "@/lib/utils";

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
            <FieldInput key={field.name} field={field} value={values[field.name]} onChange={(v) => set(field.name, v)} />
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

function FieldInput({
  field,
  value,
  onChange,
}: {
  field: CrudFormField;
  value: unknown;
  onChange: (value: unknown) => void;
}) {
  const inputClass =
    "w-full rounded-md border border-input bg-card px-3 py-2 text-sm text-foreground placeholder:text-muted-foreground focus:border-ring focus:outline-none focus:ring-1 focus:ring-ring";

  if (field.kind === "textarea") {
    return (
      <div className="space-y-1.5">
        <Label htmlFor={field.name}>
          {field.label} {field.required && <span className="text-destructive">*</span>}
        </Label>
        <textarea
          id={field.name}
          value={(value as string) ?? ""}
          onChange={(e) => onChange(e.target.value)}
          placeholder={field.placeholder}
          rows={3}
          className={cn(inputClass, "resize-y")}
        />
      </div>
    );
  }

  if (field.kind === "checkbox") {
    return (
      <label className="flex items-center gap-2 text-sm text-foreground">
        <input
          type="checkbox"
          checked={!!value}
          onChange={(e) => onChange(e.target.checked)}
          className="h-4 w-4 rounded border-border accent-[var(--primary)]"
        />
        {field.label}
      </label>
    );
  }

  if (field.kind === "select") {
    const options = field.options ?? [];
    const current = value;
    const hasMatch = current !== undefined && current !== null && options.some((o) => String(o.value) === String(current));
    return (
      <div className="space-y-1.5">
        <Label htmlFor={field.name}>
          {field.label} {field.required && <span className="text-destructive">*</span>}
        </Label>
        <select
          id={field.name}
          value={hasMatch ? String(current) : ""}
          onChange={(e) => onChange(e.target.value === "" ? "" : Number(e.target.value))}
          className={cn(inputClass, "appearance-none")}
        >
          <option value="">— Sélectionner —</option>
          {options.map((opt) => (
            <option key={opt.value} value={String(opt.value)}>
              {opt.label}
            </option>
          ))}
        </select>
      </div>
    );
  }

  const inputType =
    field.kind === "number" || field.kind === "currency"
      ? "number"
      : field.kind === "date"
        ? "date"
        : "text";

  return (
    <div className="space-y-1.5">
      <Label htmlFor={field.name}>
        {field.label} {field.required && <span className="text-destructive">*</span>}
      </Label>
      <Input
        id={field.name}
        type={inputType}
        value={(value ?? "") as string}
        onChange={(e) =>
          onChange(
            field.kind === "number" || field.kind === "currency"
              ? e.target.value === ""
                ? ""
                : Number(e.target.value)
              : e.target.value
          )
        }
        placeholder={field.placeholder}
        min={field.min}
        max={field.max}
        step={field.step}
      />
    </div>
  );
}
