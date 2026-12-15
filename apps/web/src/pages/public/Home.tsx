import { Link } from "react-router";

import AuthCard from "@/components/auth/AuthCard";
import { PATHS } from "@/routes/paths";

export default function Home() {
  return (
    <AuthCard
      title="Welcome to CommercePilot"
      subtitle="Your intelligent commerce workspace."
    >
      <p className="sub">
        Manage products, inventory, orders and AI-powered commerce workflows.
      </p>

      <Link className="btn btn-primary w-100" to={PATHS.LOGIN}>
        Get started
      </Link>
    </AuthCard>
  );
}
