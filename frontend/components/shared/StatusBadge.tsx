import React from "react";
import { cn } from "@/lib/utils";

type StatusVariant = "default" | "success" | "destructive" | "secondary" | "warning";

interface StatusBadgeProps {
  status: string;
  variant?: StatusVariant;
  className?: string;
}

const STATUS_VARIANT: Record<string, StatusVariant> = {
  // Conforme / terminé / payé → vert
  CONFORME: "success",
  payee: "success",
  emise: "success",
  termine: "success",
  terminee: "success",
  completed: "success",
  complete: "success",
  libere: "success",
  delivered: "success",
  received: "success",
  valide: "success",
  validated: "success",
  posted: "success",
  postee: "success",
  ACTIF: "success",
  FINALISED: "success",
  CURRENT: "success",
  ready: "success",
  shipped: "success",
  sent: "success",
  CLOSED: "success",
  closed: "success",
  cloturee: "success",

  // En cours / brouillon / partiel → ardoise/bleu
  brouillon: "secondary",
  draft: "secondary",
  planifie: "secondary",
  scheduled: "secondary",
  pending: "secondary",
  preparation: "secondary",
  preparing: "secondary",
  reserved: "secondary",
  in_progress: "secondary",
  en_production: "secondary",
  en_cours: "secondary",
  controle_qualite: "secondary",
  partiellement_payee: "secondary",
  partial: "secondary",
  PARTIELLEMENT_CONFORME: "secondary",
  DRAFT: "secondary",
  ARCHIVED: "secondary",
  ouverte: "secondary",
  open: "secondary",
  OPEN: "secondary",
  MAINTENANCE: "warning",
  SUSPENDU: "warning",

  // Non conforme / annulé / retard → rouge
  NON_CONFORME: "destructive",
  cancelled: "destructive",
  CANCELLED: "destructive",
  annulee: "destructive",
  en_retard: "destructive",
  INACTIF: "destructive",

  // Ambre
  REPORTEE: "warning",
};

const VARIANT_CLASSES: Record<StatusVariant, string> = {
  default: "bg-muted text-muted-foreground",
  secondary: "bg-secondary text-secondary-foreground",
  success: "bg-success/15 text-success",
  destructive: "bg-destructive/15 text-destructive",
  warning: "bg-warning/15 text-warning",
};

const humanize = (status: string): string => {
  const text = status == null ? "" : String(status);
  return text === ""
    ? "—"
    : text
        .replace(/_/g, " ")
        .toLowerCase()
        .replace(/\b\w/g, (c) => c.toUpperCase());
};

export const StatusBadge: React.FC<StatusBadgeProps> = ({
  status,
  variant,
  className,
}) => {
  const resolved = variant ?? STATUS_VARIANT[status] ?? "default";
  return (
    <span
      className={cn(
        "inline-flex items-center whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-medium",
        VARIANT_CLASSES[resolved],
        className
      )}
    >
      {humanize(status)}
    </span>
  );
};