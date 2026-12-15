import { Link, useSearchParams } from "react-router";

import AuthCard from "@/components/auth/AuthCard";
import PasswordInput from "@/components/auth/PasswordInput";
import Button from "@/components/common/Button";
import Input from "@/components/common/Input";

import { PATHS } from "@/routes/paths";

export default function ResetPassword() {
  const [searchParams] = useSearchParams();

  const token = searchParams.get("token") ?? "";

  return (
    <AuthCard
      title="Choose a new password"
      subtitle="Create a secure password for your account."
    >
      <form onSubmit={(event) => event.preventDefault()}>
        <Input label="Reset token" name="token" defaultValue={token} required />

        <PasswordInput
          label="New password"
          name="new_password"
          autoComplete="new-password"
          required
        />

        <PasswordInput
          label="Confirm password"
          name="confirm_password"
          autoComplete="new-password"
          required
        />

        <Button type="submit" fullWidth disabled>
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
