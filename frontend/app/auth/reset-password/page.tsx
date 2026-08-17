"use client";

import { Suspense } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { ResetPasswordForm } from "@/components/forms/reset-password-form";
import { AuthLayout } from "@/components/layout/auth-layout";

function ResetPasswordInner() {
  const searchParams = useSearchParams();
  const token = searchParams.get("token") ?? "";

  return <ResetPasswordForm token={token} />;
}

export default function ResetPasswordPage() {
  return (
    <AuthLayout
      title="Réinitialiser le mot de passe"
      subtitle="Choisissez un nouveau mot de passe pour votre compte"
      footer={
        <>
          Retour à la{" "}
          <Link href="/auth/login" className="font-medium text-brand hover:text-brand-hover">
            connexion
          </Link>
        </>
      }
    >
      <Suspense fallback={<p className="text-sm text-muted-foreground">Chargement…</p>}>
        <ResetPasswordInner />
      </Suspense>
    </AuthLayout>
  );
}
