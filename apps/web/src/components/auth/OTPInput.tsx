import Input from "@/components/common/Input";

import type { InputProps } from "@/components/common/Input";

export default function OTPInput(props: InputProps) {
  return (
    <Input
      label="Verification code"
      name="code"
      placeholder="Enter six-digit code"
      required
      {...props}
      type="text"
      inputMode="numeric"
      autoComplete="one-time-code"
      maxLength={6}
      minLength={6}
      pattern="[0-9]{6}"
    />
  );
}
