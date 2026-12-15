import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router";

import AuthCard from "@/components/auth/AuthCard";
import AuthMethodSelector from "@/components/auth/AuthMethodSelector";
import OTPFlow from "@/components/auth/OTPFlow";
import PasswordLoginForm from "@/components/auth/PasswordLoginForm";
import SocialLoginButtons from "@/components/auth/SocialLoginButtons";

import Alert from "@/components/common/Alert";
import Loader from "@/components/common/Loader";

import useAuthCapabilities from "@/hooks/useAuthCapabilities";

import { PATHS } from "@/routes/paths";

import type { FormMethod } from "@/types/auth.types";
import { authService } from "@/services/auth.service";
import { normalizeApiError } from "@/services/apiClient";
import useSession from "@/hooks/useSession";

export default function Login() {
  const { capabilities, loading, error, retry } = useAuthCapabilities();

  const [method, setMethod] = useState<FormMethod | null>(null);

  const [notice, setNotice] = useState("");
  const [loginError, setLoginError] = useState("");
  const [googleLoading, setGoogleLoading] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();
  const routeState = location.state as { logoutFailed?: boolean; passwordChanged?: boolean } | null;
  const { acceptLogin } = useSession();

  const methods =
    capabilities?.login_methods.filter(
      (item): item is FormMethod => item !== "google",
    ) ?? [];

  const selected =
    method !== null && methods.includes(method) ? method : methods[0];

  const googleEnabled = capabilities?.login_methods.includes("google") ?? false;

  const registrationEnabled = Boolean(
    capabilities?.public_registration &&
    capabilities.registration_methods.length > 0,
  );

  function handleMethodChange(value: FormMethod) {
    setMethod(value);
    setNotice("");
  }

  async function handleLogin(values: { identifier: string; password: string }) {
    setLoginError("");
    try {
      const result = selected === "mobile_password"
        ? await authService.loginMobile(values.identifier, values.password)
        : await authService.loginEmail(values.identifier, values.password);
      await acceptLogin(result);
      const from = (location.state as { from?: unknown } | null)?.from;
      const allowed = [PATHS.DASHBOARD, PATHS.ACCOUNT, PATHS.PROFILE, PATHS.SECURITY];
      const target = typeof from === "string" && allowed.includes(from.split("?")[0] as typeof allowed[number])
        ? from : PATHS.DASHBOARD;
      navigate(target, { replace: true });
    } catch (issue) { setLoginError(normalizeApiError(issue).message); }
  }

  async function handleGoogleLogin() {
    setLoginError(""); setGoogleLoading(true);
    try {
      const result = await authService.startGoogle();
      window.location.assign(result.authorization_url);
    } catch (issue) {
      setLoginError(normalizeApiError(issue).message);
      setGoogleLoading(false);
    }
  }

  return (
    <AuthCard
      title="Welcome back"
      subtitle="Sign in to continue to your account."
    >
      {loading ? (
        <Loader message="Loading authentication methods..." />
      ) : error ? (
        <>
          <Alert>{error}</Alert>
          <button type="button" className="btn btn-outline-primary w-100" onClick={retry}>
            Retry
          </button>
        </>
      ) : (
        <>
          {loginError && <Alert>{loginError}</Alert>}
          {routeState?.logoutFailed && <Alert variant="warning">Signed out locally. Server logout could not be confirmed.</Alert>}
          {routeState?.passwordChanged && <Alert variant="success">Password updated. Sign in again.</Alert>}
          {notice && <Alert variant="info">{notice}</Alert>}

          <AuthMethodSelector
            methods={methods}
            selected={selected}
            onChange={handleMethodChange}
          />

          {(selected === "email_password" ||
            selected === "mobile_password") && (
            <PasswordLoginForm
              key={selected}
              method={selected}
              passwordReset={capabilities?.password_reset ?? false}
              onSubmit={handleLogin}
            />
          )}

          {(selected === "email_otp" || selected === "mobile_otp") && (
            <OTPFlow key={selected} method={selected} purpose="login" />
          )}

          <SocialLoginButtons
            googleEnabled={googleEnabled}
            loading={googleLoading}
            onGoogleLogin={handleGoogleLogin}
          />

          {!selected && !googleEnabled && (
            <Alert variant="warning">
              No authentication method is available.
            </Alert>
          )}

          {registrationEnabled && (
            <p className="below">
              New to CommercePilot?{" "}
              <Link className="text-link" to={PATHS.REGISTER}>
                Create an account
              </Link>
            </p>
          )}
        </>
      )}
    </AuthCard>
  );
}
