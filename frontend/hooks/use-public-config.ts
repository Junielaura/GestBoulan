"use client";

import { useEffect, useState } from "react";

import { configApi, type PublicConfig } from "@/services/api/configApi";

const FALLBACK: PublicConfig = {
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

function applyTheme(colors: PublicConfig["colors"]): void {
  if (typeof document === "undefined") return;
  const root = document.documentElement;
  root.style.setProperty("--theme-primary", colors.primary);
  root.style.setProperty("--theme-primary-hover", colors.primary_hover);
  root.style.setProperty("--theme-primary-deep", colors.primary_deep);
  root.style.setProperty("--theme-accent", colors.accent);
  root.style.setProperty("--theme-accent-soft", colors.accent_soft);
  root.style.setProperty("--theme-background", colors.background);
}

export function usePublicConfig(): { config: PublicConfig; loading: boolean } {
  const [config, setConfig] = useState<PublicConfig>(FALLBACK);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    configApi
      .getPublic()
      .then((data) => {
        if (!active) return;
        setConfig(data);
        applyTheme(data.colors);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  return { config, loading };
}
