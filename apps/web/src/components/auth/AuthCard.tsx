import type { ReactNode } from "react";
import ThemeToggle from "@/components/navigation/ThemeToggle";

interface AuthCardProps {
  title: string;
  subtitle?: string;
  children: ReactNode;
  themeControl?: ReactNode;
  footer?: ReactNode;
}

export default function AuthCard({
  title,
  subtitle,
  children,
  themeControl,
  footer,
}: AuthCardProps) {
  return (
    <section className="auth-card">
      <div className="card-top">
        <span className="mark">C</span>

        {themeControl ?? <ThemeToggle />}
      </div>

      <p className="eyebrow">COMMERCEPILOT AI · YOUR ACCOUNT</p>

      <h1>{title}</h1>

      {subtitle && <p className="sub">{subtitle}</p>}

      {children}

      {footer}

      <footer>
        Secure account access
        <span>·</span>
        Your data stays yours
      </footer>
    </section>
  );
}
