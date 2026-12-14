import type { InputProps } from "@/components/common/Input";
import Input from "@/components/common/Input";

export default function OTPInput(props: InputProps) {
  return (
    <Input
      label="Verification code"
      name="code"
      placeholder="Enter OTP"
      required
      {...props}
      type="text"
      inputMode="numeric"
      autoComplete="one-time-code"
      pattern="[0-9]+"
    />
  );
}
