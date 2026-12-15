import type { FormMethod } from "@/types/auth.types";

interface AuthMethodSelectorProps {
  methods: FormMethod[];
  selected: FormMethod | undefined;
  onChange: (method: FormMethod) => void;
}

const METHOD_LABELS: Record<FormMethod, string> = {
  email_password: "Email password",
  email_otp: "Email OTP",
  mobile_password: "Mobile password",
  mobile_otp: "Mobile OTP",
};

export default function AuthMethodSelector({
  methods,
  selected,
  onChange,
}: AuthMethodSelectorProps) {
  if (methods.length <= 1) {
    return null;
  }

  return (
    <div
      className="d-flex flex-wrap gap-2 mb-4"
      role="group"
      aria-label="Authentication method"
    >
      {methods.map((method) => (
        <button
          key={method}
          type="button"
          aria-pressed={selected === method}
          className={`btn btn-sm ${
            selected === method ? "btn-primary" : "btn-outline-primary"
          }`}
          onClick={() => onChange(method)}
        >
          {METHOD_LABELS[method]}
        </button>
      ))}
    </div>
  );
}
