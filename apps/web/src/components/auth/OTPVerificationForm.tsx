import type { FormEvent } from "react";
import { useState } from "react";

import OTPInput from "@/components/auth/OTPInput";
import Button from "@/components/common/Button";

interface OTPVerificationFormProps {
  recipient: string;
  loading?: boolean;
  onVerify: (code: string) => void;
  onChangeRecipient: () => void;
}

export default function OTPVerificationForm({
  recipient,
  loading = false,
  onVerify,
  onChangeRecipient,
}: OTPVerificationFormProps) {
  const [code, setCode] = useState("");

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (code.length !== 6) {
      return;
    }

    onVerify(code);
  }

  return (
    <form onSubmit={handleSubmit}>
      <p className="sub">Enter the verification code for {recipient}.</p>

      <OTPInput
        value={code}
        onChange={(event) =>
          setCode(event.target.value.replace(/[^0-9]/g, "").slice(0, 6))
        }
      />

      <Button
        type="submit"
        loading={loading}
        disabled={code.length !== 6}
        fullWidth
      >
        Verify & continue
      </Button>

      <p className="below">
        <button
          type="button"
          className="text-link"
          disabled={loading}
          onClick={onChangeRecipient}
        >
          Change email or mobile number
        </button>
      </p>
    </form>
  );
}
