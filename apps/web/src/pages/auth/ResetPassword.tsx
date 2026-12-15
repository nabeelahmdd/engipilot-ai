import { Link, useSearchParams } from "react-router";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { useEffect, useState } from "react";

import AuthCard from "@/components/auth/AuthCard";
import PasswordInput from "@/components/auth/PasswordInput";
import Button from "@/components/common/Button";
import Input from "@/components/common/Input";

import { PATHS } from "@/routes/paths";
import { resetPasswordSchema } from "@/schemas/auth.schemas";
import { authService } from "@/services/auth.service";
import { normalizeApiError } from "@/services/apiClient";
import Alert from "@/components/common/Alert";

export default function ResetPassword() {
  const [searchParams, setSearchParams] = useSearchParams();

  const token = searchParams.get("token") ?? "";
  useEffect(() => {
    if (token) setSearchParams({}, { replace: true });
  }, [token, setSearchParams]);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<{
    token: string; new_password: string; confirm_password: string;
  }>({ resolver: zodResolver(resetPasswordSchema), defaultValues: { token } });
  async function submit(values: { token: string; new_password: string; confirm_password: string }) {
    setNotice(""); setError("");
    try {
      await authService.resetPassword(values);
      setNotice("Password reset. Sign in with your new password.");
    } catch (issue) { setError(normalizeApiError(issue).message); }
  }

  return (
    <AuthCard
      title="Choose a new password"
      subtitle="Create a secure password for your account."
    >
      <form onSubmit={handleSubmit(submit)} noValidate>
        {notice && <Alert variant="success">{notice}</Alert>}
        {error && <Alert>{error}</Alert>}
        <Input label="Reset token" {...register("token")} error={errors.token?.message} required />

        <PasswordInput
          label="New password"
          {...register("new_password")}
          error={errors.new_password?.message}
          autoComplete="new-password"
          required
        />

        <PasswordInput
          label="Confirm password"
          {...register("confirm_password")}
          error={errors.confirm_password?.message}
          autoComplete="new-password"
          required
        />

        <Button type="submit" fullWidth loading={isSubmitting}>
          Reset password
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
