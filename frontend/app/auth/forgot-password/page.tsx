"use client";

import Link from "next/link";
import { ForgotPasswordForm } from "@/components/forms/forgot-password-form";
import { AuthLayout } from "@/components/layout/auth-layout";

export default function ForgotPasswordPage() {
  return (
    <AuthLayout
      title="Mot de passe oublié"
      subtitle="Entrez votre email pour recevoir un lien de réinitialisation"
      footer={
        <>
          Retour à la{" "}
          <Link href="/auth/login" className="font-medium text-brand hover:text-brand-hover">
            connexion
          </Link>
        </>
      }
    >
      <ForgotPasswordForm />
    </AuthLayout>
  );
}
