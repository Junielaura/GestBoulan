import React from "react";
import { ArrowDownRight, ArrowUpRight, Minus } from "lucide-react";
import { cn } from "@/lib/utils";

interface KpiCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  trend?: { direction: "up" | "down" | "static"; percentage: number };
  icon?: React.ReactNode;
  loading?: boolean;
  error?: boolean;
}

export const KpiCard: React.FC<KpiCardProps> = ({
  title,
  value,
  subtitle,
  trend,
  icon,
  loading = false,
  error = false,
}) => {
  const trendClasses = {
    up: "text-success",
    down: "text-destructive",
    static: "text-muted-foreground",
  };

  const displayValue = error ? "—" : loading ? "…" : value;

  return (
    <div
      className={cn(
        "relative overflow-hidden rounded-lg border border-border bg-card p-5",
        error && "border-destructive/40",
      )}
    >
      <div className="flex items-start justify-between">
        <div className="min-w-0">
          <p className="text-sm font-medium text-muted-foreground">{title}</p>
          <p className="mt-2 font-display text-3xl font-semibold tracking-tight text-foreground">
            {typeof displayValue === "number" ? displayValue.toLocaleString("fr-FR") : displayValue}
          </p>
          {subtitle && <p className="mt-1 truncate text-sm text-muted-foreground">{subtitle}</p>}
          {error && <p className="mt-1 text-xs text-destructive">Données indisponibles</p>}
        </div>
        {icon && (
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-brand/10 text-brand">
            {icon}
          </div>
        )}
      </div>
      {trend && (
        <div className="mt-3 flex items-center gap-1 text-xs">
          {trend.direction === "up" ? (
            <ArrowUpRight className={cn("h-3.5 w-3.5", trendClasses.up)} />
          ) : trend.direction === "down" ? (
            <ArrowDownRight className={cn("h-3.5 w-3.5", trendClasses.down)} />
          ) : (
            <Minus className={cn("h-3.5 w-3.5", trendClasses.static)} />
          )}
          <span className={cn("font-medium", trendClasses[trend.direction])}>
            {trend.direction === "static"
              ? "Stable"
              : `${trend.direction === "up" ? "+" : "−"}${trend.percentage}%`}
          </span>
          <span className="text-muted-foreground">vs période précédente</span>
        </div>
      )}
    </div>
  );
};