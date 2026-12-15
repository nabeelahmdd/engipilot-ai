import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { Link } from "react-router";

import PasswordInput from "@/components/auth/PasswordInput";
import Button from "@/components/common/Button";
import Input from "@/components/common/Input";

import { PATHS } from "@/routes/paths";
import { emailLoginSchema, mobileLoginSchema } from "@/schemas/auth.schemas";

import type { PasswordMethod } from "@/types/auth.types";

interface PasswordLoginFormProps {
  method: PasswordMethod;
  passwordReset: boolean;
  loading?: boolean;

  onSubmit: (values: { identifier: string; password: string }) => void;
}

export default function PasswordLoginForm({
  method,
  passwordReset,
  loading = false,
  onSubmit,
}: PasswordLoginFormProps) {
  const isEmail = method === "email_password";

  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<{
    identifier: string; password: string;
  }>({ resolver: zodResolver(isEmail ? emailLoginSchema : mobileLoginSchema) });

  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate>
      <Input
        label={isEmail ? "Email address" : "Mobile number"}
        {...register("identifier")}
        error={errors.identifier?.message}
        type={isEmail ? "email" : "tel"}
        autoComplete={isEmail ? "email" : "tel"}
        required
      />

      <PasswordInput
        label="Password"
        {...register("password")}
        error={errors.password?.message}
        autoComplete="current-password"
        required
      />

      {isEmail && passwordReset && (
        <div className="form-row">
          <Link className="text-link" to={PATHS.FORGOT_PASSWORD}>
            Forgot password?
          </Link>
        </div>
      )}

      <Button type="submit" loading={loading || isSubmitting} fullWidth>
        Sign in
      </Button>
    </form>
  );
}
