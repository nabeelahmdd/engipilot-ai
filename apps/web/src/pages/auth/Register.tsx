import { Link } from "react-router";

import AuthCard from "@/components/auth/AuthCard";
import PasswordInput from "@/components/auth/PasswordInput";
import Button from "@/components/common/Button";
import Input from "@/components/common/Input";

import { PATHS } from "@/routes/paths";

export default function Register() {
  return (
    <AuthCard
      title="Create your account"
      subtitle="A few details, then we'll verify your email."
    >
      <form onSubmit={(event) => event.preventDefault()}>
        <div className="two">
          <Input
            name="first_name"
            label="First name"
            autoComplete="given-name"
          />

          <Input
            name="last_name"
            label="Last name"
            autoComplete="family-name"
          />
        </div>

        <Input
          name="email"
          label="Email address"
          type="email"
          autoComplete="email"
          required
        />

        <PasswordInput
          name="password"
          label="Password"
          autoComplete="new-password"
          required
        />

        <PasswordInput
          name="confirm_password"
          label="Confirm password"
          autoComplete="new-password"
          required
        />

        <p className="hint">
          Use a long, unique password you don't use elsewhere.
        </p>

        <Button type="submit" fullWidth disabled>
          Create account
        </Button>

        <p className="below">
          Already registered?{" "}
          <Link className="text-link" to={PATHS.LOGIN}>
            Sign in
          </Link>
        </p>
      </form>
    </AuthCard>
  );
}
