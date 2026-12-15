import { Link, useSearchParams } from "react-router";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { useEffect, useState } from "react";
import { z } from "zod";

import AuthCard from "@/components/auth/AuthCard";
import Button from "@/components/common/Button";
import Input from "@/components/common/Input";
import Alert from "@/components/common/Alert";

import { PATHS } from "@/routes/paths";
import { authService } from "@/services/auth.service";
import { normalizeApiError } from "@/services/apiClient";

const schema = z.object({ token: z.string().min(16).max(512) });

export default function VerifyEmail() {
  const [searchParams, setSearchParams] = useSearchParams();

  const token = searchParams.get("token") ?? "";
  useEffect(() => {
    if (token) setSearchParams({}, { replace: true });
  }, [token, setSearchParams]);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const { register, handleSubmit, formState: { errors, isSubmitting } } =
    useForm<{ token: string }>({ resolver: zodResolver(schema), defaultValues: { token } });

  async function submit(values: { token: string }) {
    setNotice(""); setError("");
    try {
      await authService.verifyEmail(values.token);
      setNotice("Email verified. You can now sign in.");
    } catch (issue) { setError(normalizeApiError(issue).message); }
  }

  return (
    <AuthCard
      title="Verify your email"
      subtitle="Verify your email to activate your account."
    >
      <form onSubmit={handleSubmit(submit)} noValidate>
        {notice && <Alert variant="success">{notice}</Alert>}
        {error && <Alert>{error}</Alert>}
        <Input
          label="Verification token"
          {...register("token")}
          error={errors.token?.message}
          required
        />

        <Button type="submit" fullWidth loading={isSubmitting}>
          Verify email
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
