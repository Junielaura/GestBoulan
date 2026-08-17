"use client";

import { useEffect, useState } from "react";
import { Building2, Palette } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { useRouteGuard } from "@/hooks/use-route-guard";
import { configApi, PublicConfig } from "@/services/api/configApi";

export default function SettingsPage() {
  const { allowed } = useRouteGuard({ permission: "settings.update" });

  const [config, setConfig] = useState<PublicConfig | null>(null);

  useEffect(() => {
    let cancelled = false;
    const run = async () => {
      try {
        const data = await configApi.getPublic();
        if (!cancelled) setConfig(data);
      } catch {
        if (!cancelled) setConfig(null);
      }
    };
    void run();
    return () => {
      cancelled = true;
    };
  }, []);

  if (!allowed) return null;

  const colors: Partial<PublicConfig["colors"]> = config?.colors ?? {};

  return (
    <AppShell>
      <PageHeader title="Paramètres" description="Configuration de l'entreprise et de l'interface" />

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="rounded-lg border border-border bg-card p-6">
          <h2 className="flex items-center gap-2 font-display text-lg font-semibold">
            <Building2 className="h-4 w-4 text-brand" />
            Entreprise
          </h2>
          <dl className="mt-4 space-y-3 text-sm">
            <div className="flex justify-between gap-4">
              <dt className="text-muted-foreground">Nom</dt>
              <dd className="font-medium">{config?.company?.name || "—"}</dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-muted-foreground">Slogan</dt>
              <dd>{config?.company?.slogan || "—"}</dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-muted-foreground">Description</dt>
              <dd>{config?.company?.tagline || "—"}</dd>
            </div>
          </dl>
        </section>

        <section className="rounded-lg border border-border bg-card p-6">
          <h2 className="flex items-center gap-2 font-display text-lg font-semibold">
            <Palette className="h-4 w-4 text-brand" />
            Thème
          </h2>
          <ul className="mt-4 space-y-2 text-sm">
            {[
              { label: "Couleur principale", value: colors.primary },
              { label: "Couleur principale (survol)", value: colors.primary_hover },
              { label: "Couleur principale (foncée)", value: colors.primary_deep },
              { label: "Couleur d'accent", value: colors.accent },
              { label: "Fond", value: colors.background },
            ].map(({ label, value }) => (
              <li key={label} className="flex items-center justify-between gap-4">
                <span className="text-muted-foreground">{label}</span>
                <span className="flex items-center gap-2 font-mono text-xs">
                  <span
                    className="inline-block h-4 w-4 rounded border border-border"
                    style={{ backgroundColor: value }}
                  />
                  {value || "—"}
                </span>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </AppShell>
  );
}