import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router";

import AuthCard from "@/components/auth/AuthCard";
import Alert from "@/components/common/Alert";
import Loader from "@/components/common/Loader";
import useSession from "@/hooks/useSession";
import { PATHS } from "@/routes/paths";
import { authService } from "@/services/auth.service";
import { normalizeApiError } from "@/services/apiClient";

export default function OAuthCallback() {
  const [params, setParams] = useSearchParams();
  const code = params.get("code");
  const state = params.get("state");
  const providerError = params.get("error");
  const started = useRef(false);
  const [error, setError] = useState("");
  const navigate = useNavigate();
  const { acceptLogin } = useSession();

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    setParams({}, { replace: true });
    if (providerError || !code || !state) {
      setError("Google sign-in was cancelled or could not be completed.");
      return;
    }
    void (async () => {
      try {
        const result = await authService.finishGoogle(code, state);
        await acceptLogin(result);
        navigate(PATHS.DASHBOARD, { replace: true });
      } catch (issue) { setError(normalizeApiError(issue).message); }
    })();
  }, [acceptLogin, code, navigate, providerError, setParams, state]);

  return (
    <AuthCard title="Google sign-in" subtitle="Completing your account access.">
      {error ? <Alert>{error}</Alert> : <Loader message="Completing sign-in..." />}
      {error && <p className="below"><Link className="text-link" to={PATHS.LOGIN}>Back to sign in</Link></p>}
    </AuthCard>
  );
}
