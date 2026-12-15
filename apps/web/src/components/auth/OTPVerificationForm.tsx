import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";

import OTPInput from "@/components/auth/OTPInput";
import Button from "@/components/common/Button";
import { otpSchema } from "@/schemas/auth.schemas";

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
  const { register, handleSubmit, formState: { errors, isSubmitting } } =
    useForm<{ code: string }>({ resolver: zodResolver(otpSchema) });

  return (
    <form onSubmit={handleSubmit(({ code }) => onVerify(code))} noValidate>
      <p className="sub">Enter the verification code for {recipient}.</p>

      <OTPInput {...register("code")} error={errors.code?.message} />

      <Button
        type="submit"
        loading={loading || isSubmitting}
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
