import { apiFetch } from "@/lib/http";

export interface Customer {
  id: number;
  code: string;
  name: string;
  customer_type: string;
  phone: string | null;
  email: string | null;
  address: string | null;
  city: string | null;
  payment_terms: string | null;
  credit_limit: number;
  status: string;
  is_active: boolean;
  deactivated_at: string | null;
}

export interface SalesOrder {
  id: number;
  reference: string;
  customer_id: number;
  customer_name?: string;
  status: string;
  notes: string | null;
  total_amount: number;
  discount_amount: number;
  delivered_qty: number;
  items: SalesOrderItem[];
  created_at?: string | null;
}

export interface SalesOrderItem {
  id: number;
  sales_order_id: number;
  product_id: number;
  product_label: string | null;
  quantity: number;
  unit_price: number;
  discount_percent: number;
  quantity_delivered: number;
}

export interface Delivery {
  id: number;
  delivery_number: string | null;
  order_id: number | null;
  status: string;
  scheduled_date: string | null;
  delivered_at: string | null;
  created_at: string | null;
}

export const salesApi = {
  // Customers
  getCustomers: async (params?: { page?: number; limit?: number }) => {
    const qs = new URLSearchParams();
    if (params?.page) qs.set("page", String(params.page));
    if (params?.limit) qs.set("limit", String(params.limit));
    const query = qs.toString() ? `?${qs.toString()}` : "";
    const res = await apiFetch(`/sales/customers${query}`);
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as Customer[];
  },

  createCustomer: async (data: Partial<Customer>) => {
    const res = await apiFetch("/sales/customers", { method: "POST", body: data });
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as Customer;
  },

  // Sales Orders
  getOrders: async (params?: { page?: number; limit?: number; status?: string }) => {
    const qs = new URLSearchParams();
    if (params?.page) qs.set("page", String(params.page));
    if (params?.limit) qs.set("limit", String(params.limit));
    if (params?.status) qs.set("status", params.status);
    const query = qs.toString() ? `?${qs.toString()}` : "";
    const res = await apiFetch(`/sales/orders${query}`);
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as SalesOrder[];
  },

  createOrder: async (data: Partial<SalesOrder>) => {
    const res = await apiFetch("/sales/orders", { method: "POST", body: data });
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as SalesOrder;
  },

  // Deliveries
  getDeliveries: async () => {
    const res = await apiFetch("/sales/deliveries");
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as Delivery[];
  },

  createDelivery: async (data: Partial<Delivery>) => {
    const res = await apiFetch("/sales/deliveries", { method: "POST", body: data });
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as Delivery;
  },
};
