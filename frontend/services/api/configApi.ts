import { apiFetch } from "@/lib/http";

export interface PublicConfig {
  company: {
    name: string;
    slogan: string;
    tagline: string;
  };
  colors: {
    primary: string;
    primary_hover: string;
    primary_deep: string;
    accent: string;
    accent_soft: string;
    background: string;
  };
}

export const configApi = {
  getPublic: async (): Promise<PublicConfig> => {
    const res = await apiFetch<PublicConfig>("/config/public", {
      method: "GET",
    });
    if (!res.success || !res.data) {
      return {
        company: {
          name: "GestBoulan",
          slogan: "Pilotez votre usine avec précision, du blé à la vente.",
          tagline:
            "Production, matières premières, traçabilité, ventes et comptabilité. Un ERP fiable pour une boulangerie industrielle.",
        },
        colors: {
          primary: "#0E8C8C",
          primary_hover: "#0D7A7A",
          primary_deep: "#0A5C5C",
          accent: "#D97706",
          accent_soft: "#F5E6C8",
          background: "#F4F5F6",
        },
      };
    }
    return res.data;
  },
};
