"use client";

import Link from "next/link";
import { ArrowLeft } from "lucide-react";

import { Button } from "@/components/ui/button";

export function BackToHomeButton() {
  return (
    <Link href="/dashboard" className="inline-flex">
      <Button variant="outline" size="sm" className="gap-2">
        <ArrowLeft className="h-4 w-4" />
        Retour à l&apos;accueil
      </Button>
    </Link>
  );
}
