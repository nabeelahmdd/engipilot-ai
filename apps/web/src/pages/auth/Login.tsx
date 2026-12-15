import { useState } from "react";
import { Link } from "react-router";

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

export default function Login() {
  const { capabilities, loading, error } = useAuthCapabilities();

  const [method, setMethod] = useState<FormMethod | null>(null);

  const [notice, setNotice] = useState("");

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

  function handleLogin() {
    setNotice("Password login will be connected in the API lesson.");
  }

  function handleGoogleLogin() {
    setNotice("Google authentication will be connected in the API lesson.");
  }

  return (
    <AuthCard
      title="Welcome back"
      subtitle="Sign in to continue to your account."
    >
      {loading ? (
        <Loader message="Loading authentication methods..." />
      ) : error ? (
        <Alert>{error}</Alert>
      ) : (
        <>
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
