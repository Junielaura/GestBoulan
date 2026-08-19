"use client";

import type { ReactNode } from "react";
import { BrandMark } from "@/components/brand/BrandMark";

interface AuthLayoutProps {
  title: string;
  subtitle: string;
  children: ReactNode;
  footer?: ReactNode;
}

export function AuthLayout({ title, subtitle, children, footer }: AuthLayoutProps) {
  return (
    <div className="flex min-h-screen w-full bg-[#F4F5F6]">
      {/* Panneau de marque */}
      <aside className="relative hidden w-1/2 overflow-hidden bg-gradient-to-b from-brand to-brand-deep lg:flex lg:flex-col lg:justify-between">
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
          <div className="flex h-10 w-10 items-center justify-center rounded-full bg-white/10 text-harvest-soft ring-1 ring-white/25">
            <BrandMark className="h-5 w-5" />
          </div>
          <span className="text-xl font-semibold tracking-tight text-white">
            GestBoulan
          </span>
        </div>

        <div className="relative px-10">
          <h2 className="max-w-md text-3xl font-semibold leading-snug tracking-tight text-white">
            Pilotez votre usine
            <br />
            avec précision, <span className="text-harvest-soft">du blé à la vente.</span>
          </h2>
          <p className="mt-5 max-w-md text-[15px] leading-relaxed text-teal-50/85">
            Production, matières premières, traçabilité, ventes et comptabilité.
            Un ERP fiable pour une boulangerie industrielle.
          </p>
        </div>

        <div className="relative flex items-center justify-between p-10 text-sm text-teal-100/70">
          <span>&copy; {new Date().getFullYear()} GestBoulan</span>
        </div>
      </aside>

      {/* Panneau formulaire */}
      <main className="flex w-full flex-1 items-center justify-center bg-[#F4F5F6] p-4 sm:p-8 lg:w-1/2">
        <div className="w-full max-w-md">
          {/* en-tête mobile */}
          <div className="mb-8 flex items-center gap-3 lg:hidden">
            <div className="flex h-10 w-10 items-center justify-center rounded-full bg-brand text-white">
              <BrandMark className="h-5 w-5" />
            </div>
            <span className="text-xl font-semibold tracking-tight text-gray-900">
              GestBoulan
            </span>
          </div>

          <div className="rounded-2xl border border-gray-200 bg-white p-8 sm:p-10">
            <div className="mb-8 flex items-center gap-3">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-brand/10 text-brand">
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
