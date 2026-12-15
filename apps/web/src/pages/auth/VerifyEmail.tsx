import { Link, useSearchParams } from "react-router";

import AuthCard from "@/components/auth/AuthCard";
import Button from "@/components/common/Button";
import Input from "@/components/common/Input";

import { PATHS } from "@/routes/paths";

export default function VerifyEmail() {
  const [searchParams] = useSearchParams();

  const token = searchParams.get("token") ?? "";

  return (
    <AuthCard
      title="Verify your email"
      subtitle="Verify your email to activate your account."
    >
      <form onSubmit={(event) => event.preventDefault()}>
        <Input
          label="Verification token"
          name="token"
          defaultValue={token}
          required
        />

        <Button type="submit" fullWidth disabled>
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
