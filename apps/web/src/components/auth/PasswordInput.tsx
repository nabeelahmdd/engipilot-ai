import type { InputProps } from "@/components/common/Input";
import { useId, useState } from "react";

export default function PasswordInput({
  label = "Password",
  error,
  id,
  className = "",
  ref,
  ...props
}: InputProps) {
  const [visible, setVisible] = useState(false);
  const generatedId = useId();
  const inputId = id ?? generatedId;

  return (
    <div className="mb-3">
      <label htmlFor={inputId} className="form-label">
        {label}
      </label>

      <div className="input-group">
        <input
          {...props}
          id={inputId}
          ref={ref}
          type={visible ? "text" : "password"}
          className={`form-control ${error ? "is-invalid" : ""} ${className}`}
          aria-invalid={Boolean(error)}
          aria-describedby={
            error ? `${inputId}-error` : props["aria-describedby"]
          }
        />

        <button
          type="button"
          className="btn btn-outline-secondary"
          onClick={() => setVisible((value) => !value)}
          aria-label={visible ? "Hide password" : "Show password"}
        >
          <i
            className={`bi ${visible ? "bi-eye-slash" : "bi-eye"}`}
            aria-hidden="true"
          />
        </button>
      </div>

      {error && (
        <div id={`${inputId}-error`} className="invalid-feedback d-block">
          {error}
        </div>
      )}
    </div>
  );
}
