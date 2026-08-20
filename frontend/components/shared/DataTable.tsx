import React from "react";
import { ChevronDown, ChevronLeft, ChevronRight, ChevronUp, MoreVertical } from "lucide-react";
import { cn } from "@/lib/utils";
import { formatCurrency, formatDate, formatNumber } from "@/lib/format";
import { StatusBadge } from "@/components/shared/StatusBadge";

export type DataTableColumnType = "text" | "currency" | "number" | "date" | "status";

export interface DataTableColumn<T> {
  key: string;
  header: string;
  type?: DataTableColumnType;
  accessor?: (row: T) => React.ReactNode;
  className?: string;
  sortable?: boolean;
}

export interface DataTableRowAction<T> {
  label: string;
  kind?: "default" | "destructive";
  onClick: (row: T) => void;
  visible?: (row: T) => boolean;
  /** Demander confirmation avant exécution (pour actions de workflow) */
  confirm?: {
    title: string;
    description: string;
    confirmText?: string;
    destructive?: boolean;
  };
}

interface DataTableProps<T> {
  columns: DataTableColumn<T>[];
  data: T[];
  loading?: boolean;
  error?: string | null;
  emptyMessage?: string;
  page?: number;
  total?: number;
  limit?: number;
  onPageChange?: (page: number) => void;
  sortKey?: string | null;
  sortDirection?: "asc" | "desc";
  onSortChange?: (key: string) => void;
  rowKey?: (row: T) => React.Key;
  onRowClick?: (row: T) => void;
  rowActions?: DataTableRowAction<T>[];
}

function formatCell<T>(row: T, col: DataTableColumn<T>): React.ReactNode {
  if (col.accessor) return col.accessor(row);
  const raw = (row as Record<string, unknown>)[col.key];
  switch (col.type) {
    case "currency":
      return <span className="font-tabular-nums tabular-nums">{formatCurrency(Number(raw ?? 0))}</span>;
    case "number":
      return <span className="tabular-nums">{formatNumber(Number(raw ?? 0))}</span>;
    case "date":
      return <span className="whitespace-nowrap">{formatDate(raw as string)}</span>;
    case "status":
      return <StatusBadge status={raw as string} />;
    default:
      return raw as React.ReactNode;
  }
}

export function DataTable<T>({
  columns,
  data,
  loading = false,
  error,
  emptyMessage = "Aucune donnée.",
  page = 1,
  total,
  limit = 20,
  onPageChange,
  sortKey,
  sortDirection,
  onSortChange,
  rowKey,
  onRowClick,
  rowActions,
}: DataTableProps<T>) {
  const totalPages = total !== undefined ? Math.max(1, Math.ceil(total / limit)) : 1;

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-b-2 border-primary" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-lg border border-destructive/30 bg-destructive/5 p-6 text-center">
        <p className="text-sm text-destructive">{error}</p>
      </div>
    );
  }

  if (!data || data.length === 0) {
    return (
      <div className="rounded-lg border border-border bg-card py-12 text-center">
        <p className="text-sm text-muted-foreground">{emptyMessage}</p>
      </div>
    );
  }

  const hasActions = !!rowActions?.length;

  return (
    <div className="overflow-hidden rounded-lg border border-border bg-card">
      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-border bg-muted/50">
            <tr>
              {columns.map((col) => (
                <th
                  key={col.key}
                  className={cn("px-4 py-3 font-medium text-muted-foreground", col.className)}
                >
                  {col.sortable ? (
                    <button
                      type="button"
                      onClick={() => onSortChange?.(col.key)}
                      className="inline-flex items-center gap-1 hover:text-foreground"
                    >
                      {col.header}
                      {sortKey === col.key ? (
                        sortDirection === "asc" ? (
                          <ChevronUp className="h-3.5 w-3.5" />
                        ) : (
                          <ChevronDown className="h-3.5 w-3.5" />
                        )
                      ) : null}
                    </button>
                  ) : (
                    col.header
                  )}
                </th>
              ))}
              {hasActions && <th className="px-4 py-3" />}
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {data.map((row, idx) => (
              <tr
                key={rowKey ? rowKey(row) : idx}
                onClick={() => onRowClick?.(row)}
                className={cn(
                  "transition-colors hover:bg-muted/40",
                  onRowClick && "cursor-pointer"
                )}
              >
                {columns.map((col) => (
                  <td key={col.key} className={cn("px-4 py-3", col.className)}>
                    {formatCell(row, col)}
                  </td>
                ))}
                {hasActions && (
                  <td className="px-4 py-3 text-right">
                    <RowActionsMenu actions={rowActions!} row={row} />
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {onPageChange && total !== undefined && (
        <div className="flex items-center justify-between border-t border-border px-4 py-3">
          <p className="text-xs text-muted-foreground">
            Page {page} / {totalPages} · {total} éléments
          </p>
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={page <= 1}
              onClick={() => onPageChange(page - 1)}
              className="inline-flex items-center gap-1 rounded-md border border-border px-2.5 py-1.5 text-xs font-medium hover:bg-muted disabled:opacity-40"
            >
              <ChevronLeft className="h-3.5 w-3.5" /> Précédent
            </button>
            <button
              type="button"
              disabled={page >= totalPages}
              onClick={() => onPageChange(page + 1)}
              className="inline-flex items-center gap-1 rounded-md border border-border px-2.5 py-1.5 text-xs font-medium hover:bg-muted disabled:opacity-40"
            >
              Suivant <ChevronRight className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

function RowActionsMenu<T>({ actions, row }: { actions: DataTableRowAction<T>[]; row: T }) {
  const [open, setOpen] = React.useState(false);
  const ref = React.useRef<HTMLDivElement>(null);

  React.useEffect(() => {
    const onClick = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", onClick);
    return () => document.removeEventListener("mousedown", onClick);
  }, []);

  return (
    <div ref={ref} className="relative inline-block">
      <button
        type="button"
        onClick={(e) => {
          e.stopPropagation();
          setOpen((v) => !v);
        }}
        aria-label="Actions"
        className="inline-flex h-8 w-8 items-center justify-center rounded-md border border-border text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
      >
        <MoreVertical className="h-4 w-4" />
      </button>
      {open && (
        <div
          className="absolute right-0 z-30 mt-1 w-44 overflow-hidden rounded-lg border border-border bg-card py-1 shadow-lg"
          onClick={(e) => e.stopPropagation()}
        >
          {actions
            .filter((action) => (action.visible ? action.visible(row) : true))
            .map((action) => (
            <button
              key={action.label}
              type="button"
              onClick={() => {
                setOpen(false);
                action.onClick(row);
              }}
              className={cn(
                "block w-full px-3 py-2 text-left text-sm transition-colors hover:bg-muted",
                action.kind === "destructive" ? "text-destructive" : "text-foreground"
              )}
            >
              {action.label}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
