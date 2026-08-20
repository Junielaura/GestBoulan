import { z } from "zod";

import type { CrudFormField, CrudFormFieldKind } from "./types";

const numberLikeKinds: ReadonlySet<CrudFormFieldKind> = new Set<CrudFormFieldKind>([
  "number",
  "currency",
]);

function buildFieldSchema(field: CrudFormField): z.ZodTypeAny {
  const baseRequired = !!field.required;

  if (field.kind === "checkbox") {
    return z.boolean();
  }

  if (field.kind === "select") {
    const nullable = z.union([z.number(), z.string(), z.null()]);
    if (baseRequired) {
      return nullable.refine((v) => v !== null && v !== "", {
        message: `${field.label} est requis`,
      });
    }
    return nullable.nullable().optional();
  }

  if (field.kind === "textarea" || field.kind === "text") {
    const trimmed = z
      .string({ invalid_type_error: `${field.label} doit être une chaîne` })
      .trim();
    if (baseRequired) {
      return trimmed.min(1, `${field.label} est requis`);
    }
    return trimmed.optional().or(z.literal(""));
  }

  if (field.kind === "date") {
    return z
      .string()
      .regex(/^\d{4}-\d{2}-\d{2}$/, `${field.label} doit être une date ISO (YYYY-MM-DD)`)
      .optional()
      .or(z.literal(""));
  }

  if (numberLikeKinds.has(field.kind)) {
    let coerced = z.coerce.number({
      invalid_type_error: `${field.label} doit être un nombre`,
    });

    if (typeof field.min === "number") {
      coerced = coerced.min(field.min, `${field.label} doit être ≥ ${field.min}`);
    }
    if (typeof field.max === "number") {
      coerced = coerced.max(field.max, `${field.label} doit être ≤ ${field.max}`);
    }

    if (!baseRequired) {
      return coerced.optional();
    }
    return coerced;
  }

  if (field.kind === "lines") {
    return z.array(z.record(z.unknown())).optional().default([]);
  }

  return z.unknown();
}

export function buildZodSchema(fields: CrudFormField[]): z.ZodObject<z.ZodRawShape> {
  const shape: z.ZodRawShape = {};
  for (const field of fields) {
    shape[field.name] = buildFieldSchema(field);
  }
  return z.object(shape);
}
