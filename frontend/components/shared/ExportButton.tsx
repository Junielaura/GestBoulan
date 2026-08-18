"use client";

import { Download } from "lucide-react";

import { Button } from "@/components/ui/button";

interface ExportButtonProps {
  filename: string;
  columns: { header: string; key: string }[];
  data: Record<string, unknown>[];
  disabled?: boolean;
  label?: string;
}

function toCsv(rows: Record<string, unknown>[], columns: { header: string; key: string }[]): string {
  const escape = (value: unknown): string => {
    if (value === null || value === undefined) return "";
    const str = String(value);
    if (/[",\n;]/.test(str)) {
      return `"${str.replace(/"/g, '""')}"`;
    }
    return str;
  };
  const header = columns.map((c) => escape(c.header)).join(";");
  const body = rows.map((row) => columns.map((c) => escape(row[c.key])).join(";"));
  return [header, ...body].join("\n");
}

export function ExportButton({ filename, columns, data, disabled, label = "Exporter" }: ExportButtonProps) {
  const handleExport = () => {
    const csv = "\uFEFF" + toCsv(data, columns);
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  return (
    <Button type="button" variant="outline" onClick={handleExport} disabled={disabled || data.length === 0}>
      <Download className="h-4 w-4" />
      {label}
    </Button>
  );
}
