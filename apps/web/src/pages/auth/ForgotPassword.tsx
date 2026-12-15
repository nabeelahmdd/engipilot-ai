import { Link } from "react-router";

import AuthCard from "@/components/auth/AuthCard";
import Button from "@/components/common/Button";
import Input from "@/components/common/Input";

import { PATHS } from "@/routes/paths";

export default function ForgotPassword() {
  return (
    <AuthCard
      title="Forgot your password?"
      subtitle="Enter your email to receive reset instructions."
    >
      <form onSubmit={(event) => event.preventDefault()}>
        <Input
          label="Email address"
          name="email"
          type="email"
          autoComplete="email"
          required
        />

        <Button type="submit" fullWidth disabled>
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
