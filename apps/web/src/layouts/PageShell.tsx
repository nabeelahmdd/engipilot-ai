import type { ReactNode } from "react";

import Footer from "@/components/navigation/Footer";
import Header from "@/components/navigation/Header";

interface PageShellProps {
  children: ReactNode;
}

export default function PageShell({ children }: PageShellProps) {
  return (
    <div className="page">
      <div className="ambient ambient-one" />
      <div className="ambient ambient-two" />

      <Header />

      <main className="content">{children}</main>

      <Footer />
    </div>
  );
}
