import type { ReactNode } from "react";

interface AlertProps {
  children: ReactNode;
  variant?: "success" | "danger" | "warning" | "info";
}

export default function Alert({ children, variant = "danger" }: AlertProps) {
  if (!children) return null;

  return (
    <div
      className={`alert alert-${variant}`}
      role={variant === "danger" ? "alert" : "status"}
    >
      {children}
    </div>
  );
}
