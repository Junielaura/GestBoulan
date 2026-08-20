"use client";

import React from "react";

import { CrudFormField } from "@/services/crud/types";
import { Button } from "@/components/ui/button";
import { Trash2, Plus } from "lucide-react";
import { FormFieldInput } from "./FormFieldInput";

interface LineItemsEditorProps {
  lines: Record<string, unknown>[];
  fields: CrudFormField[];
  emptyLine: () => Record<string, unknown>;
  onChange: (lines: Record<string, unknown>[]) => void;
  computeTotals?: (lines: Record<string, unknown>[]) => { label: string; value: number }[];
}

export function LineItemsEditor({
  lines,
  fields,
  emptyLine,
  onChange,
  computeTotals,
}: LineItemsEditorProps) {
  const handleLineChange = (index: number, fieldName: string, value: unknown) => {
    const newLines = [...lines];
    newLines[index] = { ...newLines[index], [fieldName]: value };
    onChange(newLines);
  };

  const addLine = () => {
    onChange([...lines, emptyLine()]);
  };

  const removeLine = (index: number) => {
    const newLines = lines.filter((_, i) => i !== index);
    onChange(newLines);
  };

  const totals = computeTotals ? computeTotals(lines) : [];

  return (
    <div className="space-y-4">
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-border">
              {fields.map((field) => (
                <th key={field.name} className="px-3 py-2 text-left font-medium text-muted-foreground">
                  {field.label}
                </th>
              ))}
              <th className="px-3 py-2 text-right font-medium text-muted-foreground" />
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {lines.map((line, index) => (
              <tr key={index} className="hover:bg-muted/40">
                {fields.map((field) => (
                  <td key={field.name} className="px-3 py-2 align-top">
                    <FormFieldInput
                      field={field}
                      value={line[field.name] ?? ""}
                      onChange={(v) => handleLineChange(index, field.name, v)}
                      useReference
                    />
                  </td>
                ))}
                <td className="px-3 py-2 text-right align-top">
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    onClick={() => removeLine(index)}
                    aria-label="Supprimer la ligne"
                    className="text-destructive hover:bg-destructive/10"
                  >
                    <Trash2 className="h-4 w-4" />
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
          {totals.length > 0 && (
            <tfoot className="border-t border-border bg-muted/30">
              <tr>
                <td colSpan={fields.length} className="px-3 py-2 text-right font-medium text-muted-foreground">
                  Totaux
                </td>
                {totals.map((total, i) => (
                  <td key={i} className="px-3 py-2 text-right font-medium">
                    {total.label} : {total.value.toLocaleString("fr-FR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                  </td>
                ))}
                <td className="px-3 py-2" />
              </tr>
            </tfoot>
          )}
        </table>
      </div>

      <Button
        type="button"
        variant="outline"
        size="sm"
        onClick={addLine}
        className="w-full justify-center gap-2"
      >
        <Plus className="h-4 w-4" />
        Ajouter une ligne
      </Button>

      {lines.length === 0 && (
        <p className="text-center text-sm text-muted-foreground">Aucune ligne. Cliquez sur « Ajouter une ligne » pour commencer.</p>
      )}
    </div>
  );
}