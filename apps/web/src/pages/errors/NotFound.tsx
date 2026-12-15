import { Link } from "react-router";

import AuthCard from "@/components/auth/AuthCard";
import { PATHS } from "@/routes/paths";

export default function NotFound() {
  return (
    <AuthCard
      title="Page not found"
      subtitle="The page you are looking for is unavailable."
    >
      <div className="text-center mb-4">
        <span className="display-3 fw-bold">404</span>
      </div>

      <Link className="btn btn-primary w-100" to={PATHS.HOME}>
        Return to home
      </Link>
    </AuthCard>
  );
}
