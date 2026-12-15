import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import type { z } from "zod";

import PasswordInput from "@/components/auth/PasswordInput";
import Button from "@/components/common/Button";
import Input from "@/components/common/Input";
import { passwordRegisterSchema } from "@/schemas/auth.schemas";

type RegisterValues = z.infer<typeof passwordRegisterSchema>;

interface PasswordRegisterFormProps {
  loading?: boolean;
  onSubmit: (values: RegisterValues) => void;
}

export default function PasswordRegisterForm({
  loading = false,
  onSubmit,
}: PasswordRegisterFormProps) {
  const { register, handleSubmit, formState: { errors, isSubmitting } } =
    useForm<RegisterValues>({ resolver: zodResolver(passwordRegisterSchema) });

  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate>
      <div className="two">
        <Input label="First name" {...register("first_name")} error={errors.first_name?.message} autoComplete="given-name" />

        <Input label="Last name" {...register("last_name")} error={errors.last_name?.message} autoComplete="family-name" />
      </div>

      <Input
        label="Email address"
        {...register("email")}
        error={errors.email?.message}
        type="email"
        autoComplete="email"
        required
      />

      <PasswordInput
        label="Password"
        {...register("password")}
        error={errors.password?.message}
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

      <p className="hint">
        Use a long, unique password you don't use elsewhere.
      </p>

      <Button type="submit" loading={loading || isSubmitting} fullWidth>
        Create account
      </Button>
    </form>
  );
}
