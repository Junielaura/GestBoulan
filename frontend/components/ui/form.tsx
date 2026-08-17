"use client";

import * as React from "react";
import {
  Controller,
  FormProvider,
  useFormContext,
  type ControllerProps,
  type FieldPath,
  type FieldValues,
} from "react-hook-form";

import { Label, Label as LabelPrimitive } from "@/components/ui/label";
import { cn } from "@/lib/utils";

const FormFieldContext = React.createContext<{ name: string } | null>(null);

export interface FormFieldProps<TFieldValues extends FieldValues>
  extends ControllerProps<TFieldValues> {
  name: FieldPath<TFieldValues>;
}

function Form<TFieldValues extends FieldValues = FieldValues>({
  ...props
}: React.ComponentProps<typeof FormProvider<TFieldValues>>) {
  return <FormProvider {...props} />;
}

const FormItem = React.forwardRef<
  HTMLDivElement,
  React.HTMLAttributes<HTMLDivElement>
>(({ className, ...props }, ref) => (
  <div
    ref={ref}
    className={cn("flex w-full flex-col gap-2", className)}
    {...props}
  />
));
FormItem.displayName = "FormItem";

const FormLabel = React.forwardRef<
  React.ElementRef<typeof LabelPrimitive>,
  React.ComponentProps<typeof LabelPrimitive>
>(({ className, ...props }, ref) => (
  <Label ref={ref} className={cn("", className)} {...props} />
));
FormLabel.displayName = "FormLabel";

const FormControl = React.forwardRef<
  HTMLDivElement,
  React.HTMLAttributes<HTMLDivElement>
>(({ className, ...props }, ref) => (
  <div
    ref={ref}
    className={cn("w-full", className)}
    {...props}
  />
));
FormControl.displayName = "FormControl";

const FormDescription = React.forwardRef<
  HTMLParagraphElement,
  React.HTMLAttributes<HTMLParagraphElement>
>(({ className, ...props }, ref) => (
  <p
    ref={ref}
    className={cn("text-sm text-muted-foreground", className)}
    {...props}
  />
));
FormDescription.displayName = "FormDescription";

function useFormField() {
  const form = useFormContext();
  const field = React.useContext(FormFieldContext);
  const name = (field?.name ?? "") as string;
  const fieldState = form.getFieldState(name, form.formState);

  return {
    ...form,
    ...field,
    ...fieldState,
    name,
    formItemId: `${name}-item`,
    formDescriptionId: `${name}-description`,
    formMessageId: `${name}-message`,
  };
}

const FormMessage = React.forwardRef<
  HTMLParagraphElement,
  React.HTMLAttributes<HTMLParagraphElement>
>(({ className, children, ...props }, ref) => {
  const { error, formMessageId } = useFormField();
  const body = children ? children : error ? String(error?.message ?? "") : null;

  if (!body) {
    return null;
  }

  return (
    <p
      ref={ref}
      id={formMessageId}
      className={cn(
        "text-sm font-medium text-destructive",
        className
      )}
      {...props}
    >
      {body}
    </p>
  );
});
FormMessage.displayName = "FormMessage";

function FormField<TFieldValues extends FieldValues = FieldValues>({
  name,
  ...props
}: FormFieldProps<TFieldValues>) {
  return (
    <FormFieldContext.Provider value={{ name }}>
      <Controller name={name} {...props} />
    </FormFieldContext.Provider>
  );
}

export {
  Form,
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
  useFormField,
};
