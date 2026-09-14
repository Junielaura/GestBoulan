import { apiFetch, apiFetchRaw } from "@/lib/http";

export interface Customer {
  id: number;
  code?: string;
  name: string;
  customer_type?: string;
  status: string;
  email?: string | null;
  phone?: string | null;
}

export interface SalesOrder {
  id: number;
  reference: string;
  customer_id: number;
  customer_name?: string;
  status: string;
  total_amount?: number;
  items?: SalesOrderItem[];
}

export interface SalesOrderItem {
  id: number;
  sales_order_id: number;
  product_id: number;
  product_name?: string;
  quantity: number;
  unit_price: number;
}

export interface Delivery {
  id: number;
  reference: string | null;
  sales_order_id: number;
  customer_id: number;
  customer_name?: string;
  status: string;
  delivery_date?: string;
  comments?: string | null;
  items?: DeliveryItem[];
}

export interface DeliveryItem {
  id: number;
  delivery_id: number;
  sales_order_item_id: number;
  quantity: number;
  condition: string;
}

export const salesApi = {
  getCustomers: async (params?: { page?: number; limit?: number }) => {
    const qs = new URLSearchParams();
    if (params?.page) qs.set("page", String(params.page));
    if (params?.limit) qs.set("limit", String(params.limit));
    const query = qs.toString() ? `?${qs.toString()}` : "";
    const res = await apiFetchRaw<{ items: Customer[]; total: number }>(`/sales/customers${query}`);
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as { items: Customer[]; total: number };
  },

  createCustomer: async (data: Partial<Customer>) => {
    const res = await apiFetch(`/sales/customers`, {
      method: "POST",
      body: JSON.stringify(data),
    });
    if (!res.success) throw new Error(res.error || "Erreur création client");
    return res.data as Customer;
  },

  getOrders: async (params?: { page?: number; limit?: number }) => {
    const qs = new URLSearchParams();
    if (params?.page) qs.set("page", String(params.page));
    if (params?.limit) qs.set("limit", String(params.limit));
    const query = qs.toString() ? `?${qs.toString()}` : "";
    const res = await apiFetchRaw<{ items: SalesOrder[]; total: number }>(`/sales/orders${query}`);
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as { items: SalesOrder[]; total: number };
  },

  createOrder: async (data: Partial<SalesOrder>) => {
    const res = await apiFetch(`/sales/orders`, {
      method: "POST",
      body: JSON.stringify(data),
    });
    if (!res.success) throw new Error(res.error || "Erreur création commande");
    return res.data as SalesOrder;
  },

  getDeliveries: async (params?: { page?: number; limit?: number }) => {
    const qs = new URLSearchParams();
    if (params?.page) qs.set("page", String(params.page));
    if (params?.limit) qs.set("limit", String(params.limit));
    const query = qs.toString() ? `?${qs.toString()}` : "";
    const res = await apiFetchRaw<{ items: Delivery[]; total: number }>(`/sales/deliveries${query}`);
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as { items: Delivery[]; total: number };
  },

  createDelivery: async (data: Partial<Delivery>) => {
    const res = await apiFetch(`/sales/deliveries`, {
      method: "POST",
      body: JSON.stringify(data),
    });
    if (!res.success) throw new Error(res.error || "Erreur création livraison");
    return res.data as Delivery;
  },

  getDelivery: async (id: number) => {
    const res = await apiFetchRaw(`/sales/deliveries/${id}`);
    if (!res.success) throw new Error(res.error || "Erreur");
    return res.data as Delivery;
  },
};