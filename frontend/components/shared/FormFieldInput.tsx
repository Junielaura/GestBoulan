"use client";

import React from "react";

import { CrudFormField } from "@/services/crud/types";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { cn } from "@/lib/utils";
import { ReferenceSelect } from "./ReferenceSelect";

interface FormFieldInputProps {
  field: CrudFormField;
  value: unknown;
  onChange: (value: unknown) => void;
  disabled?: boolean;
  /** Si true, utilise ReferenceSelect pour les champs reference */
  useReference?: boolean;
}

export function FormFieldInput({
  field,
  value,
  onChange,
  disabled = false,
  useReference = true,
}: FormFieldInputProps) {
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
          disabled={disabled}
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
          disabled={disabled}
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
          disabled={disabled}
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

  if (useReference && field.reference) {
    return (
      <div className="space-y-1.5">
        <Label htmlFor={field.name}>
          {field.label} {field.required && <span className="text-destructive">*</span>}
        </Label>
        <ReferenceSelect
          source={field.reference.source}
          value={value as number | string | null}
          onChange={onChange}
          placeholder={field.placeholder}
          disabled={disabled}
          required={field.required}
        />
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
        disabled={disabled}
      />
    </div>
  );
}