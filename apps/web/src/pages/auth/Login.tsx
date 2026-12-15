import { Link } from "react-router";

import AuthCard from "@/components/auth/AuthCard";
import PasswordInput from "@/components/auth/PasswordInput";
import Button from "@/components/common/Button";
import Input from "@/components/common/Input";

import { PATHS } from "@/routes/paths";

export default function Login() {
  return (
    <AuthCard
      title="Welcome back"
      subtitle="Sign in to continue to your account."
    >
      <form onSubmit={(event) => event.preventDefault()}>
        <Input
          label="Email address"
          name="email"
          type="email"
          autoComplete="email"
          required
        />

        <PasswordInput
          name="password"
          label="Password"
          autoComplete="current-password"
          required
        />

        <div className="form-row">
          <Link className="text-link" to={PATHS.FORGOT_PASSWORD}>
            Forgot password?
          </Link>
        </div>

        <Button type="submit" fullWidth disabled>
          Sign in
        </Button>

        <p className="below">
          New to CommercePilot?{" "}
          <Link className="text-link" to={PATHS.REGISTER}>
            Create an account
          </Link>
        </p>
      </form>
    </AuthCard>
  );
}
