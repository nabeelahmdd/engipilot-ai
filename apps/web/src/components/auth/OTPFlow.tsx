import { useState } from "react";

import OTPRequestForm from "@/components/auth/OTPRequestForm";
import OTPVerificationForm from "@/components/auth/OTPVerificationForm";
import Alert from "@/components/common/Alert";
import { authService } from "@/services/auth.service";
import { normalizeApiError } from "@/services/apiClient";
import useSession from "@/hooks/useSession";
import { useNavigate } from "react-router";
import { PATHS } from "@/routes/paths";

import type { AuthPurpose, OTPMethod } from "@/types/auth.types";

interface OTPFlowProps {
  method: OTPMethod;
  purpose: AuthPurpose;
}

export default function OTPFlow({ method, purpose }: OTPFlowProps) {
  const [step, setStep] = useState<
    { kind: "request" } | { kind: "verify"; recipient: string; challengeId: string }
  >({ kind: "request" });
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [resending, setResending] = useState(false);
  const { acceptLogin } = useSession();
  const navigate = useNavigate();

  async function handleRequest(recipient: string) {
    setNotice(""); setError("");
    try {
      const result = await authService.requestOtp(method, purpose, recipient);
      setStep({ kind: "verify", recipient, challengeId: result.challenge_id });
      setNotice(result.message);
    } catch (issue) { setError(normalizeApiError(issue).message); }
  }

  async function handleVerify(code: string) {
    if (step.kind !== "verify") return;
    setError("");
    try {
      const result = await authService.verifyOtp(method, purpose, step.recipient, step.challengeId, code);
      await acceptLogin(result);
      navigate(PATHS.DASHBOARD, { replace: true });
    } catch (issue) { setError(normalizeApiError(issue).message); }
  }

  async function resend() {
    if (step.kind !== "verify") return;
    setResending(true); setError(""); setNotice("");
    try {
      const result = await authService.requestOtp(method, purpose, step.recipient);
      setStep({ ...step, challengeId: result.challenge_id });
      setNotice(result.message);
    } catch (issue) { setError(normalizeApiError(issue).message); }
    finally { setResending(false); }
  }

  return (
    <>
      <p className="hint">
        {purpose === "login"
          ? "Sign in using a one-time verification code."
          : "Create an account using a verification code."}
      </p>

      {notice && <Alert variant="info">{notice}</Alert>}
      {error && <Alert>{error}</Alert>}

      {step.kind === "request" ? <OTPRequestForm method={method} onRequest={handleRequest} /> : (
        <>
          <OTPVerificationForm
            recipient={step.recipient}
            onVerify={handleVerify}
            onChangeRecipient={() => { setStep({ kind: "request" }); setNotice(""); setError(""); }}
          />
          <button type="button" className="btn btn-link w-100" disabled={resending} onClick={resend}>
            {resending ? "Please wait..." : "Request a new code"}
          </button>
        </>
      )}
    </>
  );
}
