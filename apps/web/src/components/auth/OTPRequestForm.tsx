import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";

import Button from "@/components/common/Button";
import Input from "@/components/common/Input";

import type { OTPMethod } from "@/types/auth.types";
import { emailRecipientSchema, mobileRecipientSchema } from "@/schemas/auth.schemas";

interface OTPRequestFormProps {
  method: OTPMethod;
  loading?: boolean;
  onRequest: (recipient: string) => void;
}

export default function OTPRequestForm({
  method,
  loading = false,
  onRequest,
}: OTPRequestFormProps) {
  const isEmail = method === "email_otp";

  const { register, handleSubmit, formState: { errors, isSubmitting } } =
    useForm<{ recipient: string }>({ resolver: zodResolver(isEmail ? emailRecipientSchema : mobileRecipientSchema) });

  return (
    <form onSubmit={handleSubmit(({ recipient }) => onRequest(recipient))} noValidate>
      <Input
        label={isEmail ? "Email address" : "Mobile number"}
        {...register("recipient")}
        error={errors.recipient?.message}
        type={isEmail ? "email" : "tel"}
        autoComplete={isEmail ? "email" : "tel"}
        placeholder={isEmail ? "" : "+919876543210"}
        required
      />

      <Button type="submit" loading={loading || isSubmitting} fullWidth>
        Send verification code
      </Button>
    </form>
  );
}
