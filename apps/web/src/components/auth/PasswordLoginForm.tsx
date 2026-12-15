import type { FormEvent } from "react";
import { Link } from "react-router";

import PasswordInput from "@/components/auth/PasswordInput";
import Button from "@/components/common/Button";
import Input from "@/components/common/Input";

import { PATHS } from "@/routes/paths";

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

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const form = new FormData(event.currentTarget);

    onSubmit({
      identifier: String(form.get("identifier") ?? ""),
      password: String(form.get("password") ?? ""),
    });
  }

  return (
    <form onSubmit={handleSubmit}>
      <Input
        label={isEmail ? "Email address" : "Mobile number"}
        name="identifier"
        type={isEmail ? "email" : "tel"}
        autoComplete={isEmail ? "email" : "tel"}
        required
      />

      <PasswordInput
        label="Password"
        name="password"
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

      <Button type="submit" loading={loading} fullWidth>
        Sign in
      </Button>
    </form>
  );
}
