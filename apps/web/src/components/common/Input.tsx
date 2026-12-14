import type { InputHTMLAttributes } from "react";
import { useId } from "react";

export interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
}

export default function Input({
  label,
  error,
  id,
  className = "",
  ...props
}: InputProps) {
  const generatedId = useId();
  const inputId = id ?? generatedId;

  return (
    <div className="mb-3">
      {label && (
        <label htmlFor={inputId} className="form-label">
          {label}
        </label>
      )}

      <input
        {...props}
        id={inputId}
        className={`form-control ${error ? "is-invalid" : ""} ${className}`}
        aria-invalid={Boolean(error)}
        aria-describedby={
          error ? `${inputId}-error` : props["aria-describedby"]
        }
      />

      {error && (
        <div id={`${inputId}-error`} className="invalid-feedback">
          {error}
        </div>
      )}
    </div>
  );
}
