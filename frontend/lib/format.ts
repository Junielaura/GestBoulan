import { format } from "date-fns";
import { fr } from "date-fns/locale";

const FORMATS: Record<"short" | "medium" | "long", string> = {
  short: "dd/MM/yyyy",
  medium: "dd/MM/yyyy HH:mm",
  long: "EEEE d MMMM yyyy",
};

// Formatage de devise
export const formatCurrency = (amount: number | null | undefined, currency: string = "XOF"): string => {
  if (amount === null || amount === undefined || isNaN(amount)) return "0 FCFA";
  return new Intl.NumberFormat("fr-FR", {
    style: "currency",
    currency,
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(amount);
};

// Formatage de date
export const formatDate = (date: string | Date | null | undefined, pattern: "short" | "medium" | "long" = "medium"): string => {
  if (!date) return "";
  const dateObj = typeof date === "string" ? new Date(date) : date;
  if (isNaN(dateObj.getTime())) return "";
  return format(dateObj, FORMATS[pattern], { locale: fr });
};

// Formatage de nombre
export const formatNumber = (num: number | null | undefined): string => {
  if (num === null || num === undefined || isNaN(num)) return "0";
  return new Intl.NumberFormat("fr-FR").format(num);
};

// Formatage pourcentage
export const formatPercentage = (value: number | null | undefined): string => {
  if (value === null || value === undefined || isNaN(value)) return "0,00%";
  return `${new Intl.NumberFormat("fr-FR", { style: "percent", minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(value / 100)}`;
};
