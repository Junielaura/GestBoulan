"use client";

import { Download } from "lucide-react";

import { Button } from "@/components/ui/button";

interface ExportButtonProps {
  filename: string;
  columns: { header: string; key: string }[];
  data: Record<string, unknown>[];
  fetchData?: (params: any) => Promise<any[]>;
  fetchParams?: any;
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

export function ExportButton({ filename, columns, data, fetchData, fetchParams, disabled, label = "Exporter" }: ExportButtonProps) {
  const handleExport = async () => {
    const rows = fetchData ? await fetchData(fetchParams) : data;
    const csv = "\uFEFF" + toCsv(rows, columns);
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
    <Button type="button" variant="outline" onClick={handleExport} disabled={disabled || (fetchData ? false : data.length === 0)}>
      <Download className="h-4 w-4" />
      {label}
    </Button>
  );
}
