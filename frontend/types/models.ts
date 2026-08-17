export type AccountType = 
  | "ACTIF" 
  | "DETTE" 
  | "CAPITAL" 
  | "REVENUS" 
  | "DEPENSE";

export type JournalType = 
  | "GENERAL" 
  | "ACHAT" 
  | "VENTE" 
  | "BANQUE" 
  | "CAISSE";

export type EntryStatus = 
  | "brouillon" 
  | "postee" 
  | "annulee";

export type PeriodStatus = 
  | "ouverte" 
  | "fermee";

export type FiscalYearStatus = 
  | "ouverte" 
  | "cloturee";

export interface Account {
  id: string;
  code: string;
  name: string;
  account_type: AccountType;
  description?: string | null;
  is_active: boolean;
  deactivated_at?: string | null;
  created_at?: string;
  updated_at?: string;
}

export interface FiscalYear {
  id: string;
  code: string;
  name: string;
  start_date: string;
  end_date: string;
  status: FiscalYearStatus;
  is_closed: boolean;
}

export interface AccountingPeriod {
  id: string;
  code: string;
  name: string;
  fiscal_year_id: string;
  number: number;
  start_date: string;
  end_date: string;
  status: PeriodStatus;
  is_closed: boolean;
}

export interface Journal {
  id: string;
  code: string;
  name: string;
  journal_type: JournalType;
  is_active: boolean;
}

export interface JournalEntryLine {
  id: string;
  entry_id: string;
  account_id: string;
  debit: number;
  credit: number;
  narration?: string | null;
}

export interface JournalEntry {
  id: string;
  period_id: string;
  journal_id: string;
  description?: string | null;
  entry_date: string;
  status: EntryStatus;
  lines: JournalEntryLine[];
}

export interface Customer {
  id: string;
  name: string;
  code: string;
  email: string | null;
  phone: string | null;
  is_active: boolean;
}

export interface Supplier {
  id: string;
  name: string;
  code: string;
  email: string | null;
  phone: string | null;
  is_active: boolean;
}

export interface Invoice {
  id: string;
  reference: string;
  customer_id: string;
  total_amount: number;
  status: string;
  issue_date: string;
  due_date: string;
  lines: InvoiceLine[];
}

export interface InvoiceLine {
  id: string;
  product_id?: string | null;
  description: string;
  quantity: number;
  unit_price: number;
  total_price: number;
}
