import type { FormEvent } from "react";

import Button from "@/components/common/Button";
import Input from "@/components/common/Input";

import type { OTPMethod } from "@/types/auth.types";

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

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const form = new FormData(event.currentTarget);

    const recipient = String(form.get("recipient") ?? "").trim();

    onRequest(recipient);
  }

  return (
    <form onSubmit={handleSubmit}>
      <Input
        label={isEmail ? "Email address" : "Mobile number"}
        name="recipient"
        type={isEmail ? "email" : "tel"}
        autoComplete={isEmail ? "email" : "tel"}
        placeholder={isEmail ? "" : "+919876543210"}
        required
      />

      <Button type="submit" loading={loading} fullWidth>
        Send verification code
      </Button>
    </form>
  );
}
