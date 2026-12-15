import { Link } from "react-router";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { useState } from "react";

import AuthCard from "@/components/auth/AuthCard";
import Button from "@/components/common/Button";
import Input from "@/components/common/Input";

import { PATHS } from "@/routes/paths";
import { forgotPasswordSchema } from "@/schemas/auth.schemas";
import { authService } from "@/services/auth.service";
import { normalizeApiError } from "@/services/apiClient";
import Alert from "@/components/common/Alert";

export default function ForgotPassword() {
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const { register, handleSubmit, formState: { errors, isSubmitting } } =
    useForm<{ email: string }>({ resolver: zodResolver(forgotPasswordSchema) });
  async function submit({ email }: { email: string }) {
    setNotice(""); setError("");
    try {
      await authService.forgotPassword(email);
      setNotice("If an eligible account exists, reset instructions will be sent.");
    } catch (issue) { setError(normalizeApiError(issue).message); }
  }
  return (
    <AuthCard
      title="Forgot your password?"
      subtitle="Enter your email to receive reset instructions."
    >
      <form onSubmit={handleSubmit(submit)} noValidate>
        {notice && <Alert variant="success">{notice}</Alert>}
        {error && <Alert>{error}</Alert>}
        <Input
          label="Email address"
          {...register("email")}
          error={errors.email?.message}
          type="email"
          autoComplete="email"
          required
        />

        <Button type="submit" fullWidth loading={isSubmitting}>
          Send reset instructions
        </Button>

        <p className="below">
          <Link className="text-link" to={PATHS.LOGIN}>
            Back to sign in
          </Link>
        </p>
      </form>
    </AuthCard>
  );
}
