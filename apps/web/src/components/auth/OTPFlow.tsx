import { useState } from "react";

import OTPRequestForm from "@/components/auth/OTPRequestForm";
import OTPVerificationForm from "@/components/auth/OTPVerificationForm";
import Alert from "@/components/common/Alert";

import type { AuthPurpose, OTPMethod } from "@/types/auth.types";

interface OTPFlowProps {
  method: OTPMethod;
  purpose: AuthPurpose;
}

export default function OTPFlow({ method, purpose }: OTPFlowProps) {
  const [recipient, setRecipient] = useState<string | null>(null);

  const [notice, setNotice] = useState("");

  function handleRequest(value: string) {
    setRecipient(value);

    setNotice("UI preview only. No verification code has been sent.");
  }

  function handleVerify() {
    setNotice("OTP verification will be connected in the API lesson.");
  }

  function handleChangeRecipient() {
    setRecipient(null);
    setNotice("");
  }

  return (
    <>
      <p className="hint">
        {purpose === "login"
          ? "Sign in using a one-time verification code."
          : "Create an account using a verification code."}
      </p>

      {notice && <Alert variant="info">{notice}</Alert>}

      {recipient === null ? (
        <OTPRequestForm method={method} onRequest={handleRequest} />
      ) : (
        <OTPVerificationForm
          recipient={recipient}
          onVerify={handleVerify}
          onChangeRecipient={handleChangeRecipient}
        />
      )}
    </>
  );
}
