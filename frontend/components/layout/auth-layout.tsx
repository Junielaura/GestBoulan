"use client";

import type { ReactNode } from "react";
import { BrandMark } from "@/components/brand/BrandMark";
import { usePublicConfig } from "@/hooks/use-public-config";

interface AuthLayoutProps {
  title: string;
  subtitle: string;
  children: ReactNode;
  footer?: ReactNode;
}

export function AuthLayout({ title, subtitle, children, footer }: AuthLayoutProps) {
  const { config } = usePublicConfig();
  const { company, colors } = config;

  return (
    <div className="flex min-h-screen w-full" style={{ background: colors.background }}>
      {/* Panneau de marque */}
      <aside
        className="relative hidden w-1/2 overflow-hidden lg:flex lg:flex-col lg:justify-between"
        style={{
          background: `linear-gradient(180deg, ${colors.primary} 0%, ${colors.primary_deep} 100%)`,
        }}
      >
        {/* trame très subtile */}
        <div
          className="absolute inset-0 opacity-[0.06]"
          style={{
            backgroundImage:
              "radial-gradient(circle at 25% 30%, #ffffff 1.25px, transparent 1.25px)",
            backgroundSize: "44px 44px",
          }}
        />

        <div className="relative flex items-center gap-3 p-10">
          <div
            className="flex h-10 w-10 items-center justify-center rounded-full bg-white/10 ring-1 ring-white/25"
            style={{ color: colors.accent_soft }}
          >
            <BrandMark className="h-5 w-5" />
          </div>
          <span className="text-xl font-semibold tracking-tight text-white">
            {company.name}
          </span>
        </div>

        <div className="relative px-10">
          <h2 className="max-w-md text-3xl font-semibold leading-snug tracking-tight text-white">
            <span style={{ color: colors.accent_soft }}>{company.slogan}</span>
          </h2>
          <p className="mt-5 max-w-md text-[15px] leading-relaxed text-teal-50/85">
            {company.tagline}
          </p>
        </div>

        <div className="relative flex items-center justify-between p-10 text-sm text-teal-100/70">
          <span>
            &copy; {new Date().getFullYear()} {company.name}
          </span>
        </div>
      </aside>

      {/* Panneau formulaire */}
      <main className="flex w-full flex-1 items-center justify-center p-4 sm:p-8 lg:w-1/2">
        <div className="w-full max-w-md">
          {/* en-tête mobile */}
          <div className="mb-8 flex items-center gap-3 lg:hidden">
            <div
              className="flex h-10 w-10 items-center justify-center rounded-full text-white"
              style={{ background: colors.primary }}
            >
              <BrandMark className="h-5 w-5" />
            </div>
            <span className="text-xl font-semibold tracking-tight text-gray-900">
              {company.name}
            </span>
          </div>

          <div className="rounded-2xl border border-gray-200 bg-white p-8 sm:p-10">
            <div className="mb-8 flex items-center gap-3">
              <div
                className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full"
                style={{ background: `${colors.primary}1A`, color: colors.primary }}
              >
                <BrandMark className="h-5 w-5" />
              </div>
              <div>
                <h1 className="text-xl font-semibold tracking-tight text-gray-900">
                  {title}
                </h1>
                <p className="mt-0.5 text-sm text-gray-500">{subtitle}</p>
              </div>
            </div>

            {children}

            {footer && (
              <div className="mt-6 border-t border-gray-100 pt-5 text-center text-sm text-gray-500">
                {footer}
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
