import type { FormEvent } from "react";

import PasswordInput from "@/components/auth/PasswordInput";
import Button from "@/components/common/Button";
import Input from "@/components/common/Input";

interface RegisterValues {
  first_name: string;
  last_name: string;
  email: string;
  password: string;
  confirm_password: string;
}

interface PasswordRegisterFormProps {
  loading?: boolean;
  onSubmit: (values: RegisterValues) => void;
}

export default function PasswordRegisterForm({
  loading = false,
  onSubmit,
}: PasswordRegisterFormProps) {
  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const form = new FormData(event.currentTarget);

    onSubmit({
      first_name: String(form.get("first_name") ?? ""),
      last_name: String(form.get("last_name") ?? ""),
      email: String(form.get("email") ?? ""),
      password: String(form.get("password") ?? ""),
      confirm_password: String(form.get("confirm_password") ?? ""),
    });
  }

  return (
    <form onSubmit={handleSubmit}>
      <div className="two">
        <Input label="First name" name="first_name" autoComplete="given-name" />

        <Input label="Last name" name="last_name" autoComplete="family-name" />
      </div>

      <Input
        label="Email address"
        name="email"
        type="email"
        autoComplete="email"
        required
      />

      <PasswordInput
        label="Password"
        name="password"
        autoComplete="new-password"
        required
      />

      <PasswordInput
        label="Confirm password"
        name="confirm_password"
        autoComplete="new-password"
        required
      />

      <p className="hint">
        Use a long, unique password you don't use elsewhere.
      </p>

      <Button type="submit" loading={loading} fullWidth>
        Create account
      </Button>
    </form>
  );
}
