"use client";

import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Button } from "@/components/ui/button";
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form";
import { Input } from "@/components/ui/input";
import { useForgotPassword } from "@/hooks/use-auth";
import { Loader2 } from "lucide-react";

const forgotSchema = z.object({
  email: z.string().email("Email invalide"),
});

export function ForgotPasswordForm() {
  const forgot = useForgotPassword();
  const form = useForm({
    resolver: zodResolver(forgotSchema),
    defaultValues: { email: "" },
  });

  return (
    <div className="space-y-5">
      {forgot.error && (
        <div className="p-3.5 bg-red-50 border border-red-200 rounded-lg">
          <p className="text-sm text-red-700">{forgot.error}</p>
        </div>
      )}

      {forgot.success && (
        <div className="p-3.5 bg-green-50 border border-green-200 rounded-lg">
          <p className="text-sm text-green-700">
            Si un compte est associé à cet email, un lien de réinitialisation
            sécurisé lui a été envoyé. Vérifiez votre boîte de réception.
          </p>
        </div>
      )}

      <Form {...form}>
        <form
          onSubmit={form.handleSubmit((data) => forgot.mutate(data.email))}
          className="space-y-5"
        >
          <FormField
            control={form.control}
            name="email"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Email</FormLabel>
                <FormControl>
                  <Input placeholder="vous@votre-boulangerie.fr" type="email" autoComplete="email" {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
          <Button
            type="submit"
            className="w-full bg-brand hover:bg-brand-hover text-white"
            disabled={forgot.isPending}
          >
            {forgot.isPending && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
            Envoyer le lien de réinitialisation
          </Button>
        </form>
      </Form>
    </div>
  );
}
