import { apiFetch, apiFetchRaw } from "@/lib/http";

export interface Account {
  id: number;
  code: string;
  name: string;
  account_type: string;
  description: string | null;
  is_active: boolean;
  deactivated_at: string | null;
}

export interface JournalEntry {
  id: number;
  entry_number: string;
  journal_id: number;
  journal_code?: string;
  fiscal_year_id: number;
  accounting_period_id: number;
  description: string;
  reference: string | null;
  entry_date: string;
  status: string;
  total_debit: number;
  total_credit: number;
  created_by_user_id: number | null;
  posted_at: string | null;
  created_at: string | null;
  lines: JournalEntryLine[];
}

export interface JournalEntryLine {
  id: number;
  entry_id: number;
  account_id: number;
  account_code?: string;
  account_name?: string;
  debit: number;
  credit: number;
  description: string | null;
}

export interface TrialBalanceItem {
  code: string;
  name: string;
  account_type: string | null;
  total_debit: number;
  total_credit: number;
  balance: number;
}

export interface BalanceSheetItem {
  account_code: string;
  account_name: string;
  amount: number;
  type: "asset" | "liability" | "equity";
}

export interface IncomeStatementItem {
  account_code: string;
  account_name: string;
  amount: number;
  type: "revenue" | "expense";
}

export interface TreasuryItem {
  date: string;
  description: string;
  amount: number;
  balance: number;
  type: "debit" | "credit";
}

export const accountingApi = {
  // Journal Entries
  createJournalEntry: async (data: Partial<JournalEntry>) => {
    const res = await apiFetch("/accounting/journal-entries", { method: "POST", body: data });
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data;
  },

  getJournalEntries: async (params?: { page?: number; limit?: number }) => {
    const qs = new URLSearchParams();
    if (params?.page !== undefined) qs.set("page", String(params.page));
    if (params?.limit !== undefined) qs.set("limit", String(params.limit));
    const query = qs.toString() ? `?${qs.toString()}` : "";
    const res = await apiFetchRaw<{
      items: JournalEntry[];
      total: number;
      page: number;
      limit: number;
    }>(`/accounting/journal-entries${query}`);
    if (!res.success || !res.data) throw new Error(res.error || "Erreur");
    return res.data;
  },

  postJournalEntry: async (entryId: number) => {
    const res = await apiFetch(`/accounting/journal-entries/${entryId}/post`, { method: "POST" });
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data;
  },

  cancelJournalEntry: async (entryId: number) => {
    const res = await apiFetch(`/accounting/journal-entries/${entryId}/cancel`, { method: "POST" });
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data;
  },

  reverseJournalEntry: async (entryId: number) => {
    const res = await apiFetch<JournalEntry>(`/accounting/journal-entries/${entryId}/reverse`, {
      method: "POST",
    });
    if (!res.success) {
      return {
        success: false as const,
        code: res.code,
        error: res.error,
      };
    }
    return {
      success: true as const,
      data: res.data as JournalEntry,
    };
  },

  // Reports
  getTrialBalance: async () => {
    const res = await apiFetch("/accounting/trial-balance");
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as TrialBalanceItem[];
  },

  getBalanceSheet: async () => {
    const res = await apiFetch("/accounting/balance-sheet");
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as BalanceSheetItem[];
  },

  getIncomeStatement: async () => {
    const res = await apiFetch("/accounting/income-statement");
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as IncomeStatementItem[];
  },

  // Accounts
  getAccounts: async () => {
    const res = await apiFetch("/accounting/accounts");
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as Account[];
  },

  // Fiscal years & periods
  getFiscalYears: async () => {
    const res = await apiFetch("/accounting/fiscal-years");
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data;
  },

  getAccountingPeriods: async () => {
    const res = await apiFetch("/accounting/accounting-periods");
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data;
  },

  closePeriod: async (periodId: number) => {
    const res = await apiFetch(`/accounting/accounting-periods/${periodId}/close`, { method: "POST" });
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data;
  },
};
