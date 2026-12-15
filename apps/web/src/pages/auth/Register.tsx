import { useState } from "react";
import { Link } from "react-router";

import AuthCard from "@/components/auth/AuthCard";
import AuthMethodSelector from "@/components/auth/AuthMethodSelector";
import OTPFlow from "@/components/auth/OTPFlow";
import PasswordRegisterForm from "@/components/auth/PasswordRegisterForm";

import Alert from "@/components/common/Alert";
import Loader from "@/components/common/Loader";

import useAuthCapabilities from "@/hooks/useAuthCapabilities";

import { PATHS } from "@/routes/paths";

import type { FormMethod } from "@/types/auth.types";
import { authService } from "@/services/auth.service";
import { normalizeApiError } from "@/services/apiClient";

export default function Register() {
  const { capabilities, loading, error, retry } = useAuthCapabilities();

  const [method, setMethod] = useState<FormMethod | null>(null);

  const [notice, setNotice] = useState("");
  const [registerError, setRegisterError] = useState("");

  const methods: FormMethod[] = capabilities?.public_registration
    ? capabilities.registration_methods
    : [];

  const selected =
    method !== null && methods.includes(method) ? method : methods[0];

  function handleMethodChange(value: FormMethod) {
    setMethod(value);
    setNotice("");
    setRegisterError("");
  }

  async function handleRegister(values: {
    email: string; password: string; confirm_password: string;
    first_name: string; last_name: string;
  }) {
    setNotice(""); setRegisterError("");
    try {
      await authService.register(values);
      setNotice("Registration received. Check your email for a verification link if one is sent.");
    } catch (issue) {
      setRegisterError(normalizeApiError(issue).message);
    }
  }

  return (
    <AuthCard
      title="Create your account"
      subtitle="Choose how you would like to register."
    >
      {loading ? (
        <Loader message="Loading registration methods..." />
      ) : error ? (
        <>
          <Alert>{error}</Alert>
          <button type="button" className="btn btn-outline-primary w-100" onClick={retry}>
            Retry
          </button>
        </>
      ) : (
        <>
          {notice && <Alert variant="info">{notice}</Alert>}
          {registerError && <Alert>{registerError}</Alert>}

          {methods.length === 0 ? (
            <Alert variant="warning">
              Public registration is currently unavailable.
            </Alert>
          ) : (
            <>
              <AuthMethodSelector
                methods={methods}
                selected={selected}
                onChange={handleMethodChange}
              />

              {selected === "email_password" && (
                <PasswordRegisterForm onSubmit={handleRegister} />
              )}

              {(selected === "email_otp" || selected === "mobile_otp") && (
                <OTPFlow key={selected} method={selected} purpose="register" />
              )}
            </>
          )}

          <p className="below">
            Already registered?{" "}
            <Link className="text-link" to={PATHS.LOGIN}>
              Sign in
            </Link>
          </p>
        </>
      )}
    </AuthCard>
  );
}
