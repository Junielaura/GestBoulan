"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/store/authStore";
import { LoginForm } from "@/components/forms/login-form";
import { AuthLayout } from "@/components/layout/auth-layout";

export default function LoginPage() {
  const router = useRouter();
  const { isAuthenticated, isLoading, user } = useAuth();

  useEffect(() => {
    if (user !== undefined && !isLoading && isAuthenticated) {
      router.replace("/dashboard");
    }
  }, [isAuthenticated, isLoading, user, router]);

  if (isAuthenticated && !isLoading) {
    return null;
  }

  return (
    <AuthLayout
      title="Connexion"
      subtitle="Accédez à votre tableau de bord GestBoulan ERP"
    >
      <LoginForm />
    </AuthLayout>
  );
}
