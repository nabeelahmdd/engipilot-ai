import type { ReactNode } from "react";

interface AuthCardProps {
  title: string;
  subtitle?: string;
  children: ReactNode;
  footer?: ReactNode;
}

export default function AuthCard({
  title,
  subtitle,
  children,
  footer,
}: AuthCardProps) {
  return (
    <section className="card border-0 shadow-sm auth-card">
      <div className="card-body p-4 p-md-5">
        <div className="text-center mb-4">
          <h1 className="h3 fw-bold">{title}</h1>

          {subtitle && <p className="text-body-secondary mb-0">{subtitle}</p>}
        </div>

        {children}

        {footer && <div className="text-center mt-4">{footer}</div>}
      </div>
    </section>
  );
}
