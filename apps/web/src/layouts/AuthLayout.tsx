import { Outlet } from "react-router";

import PageShell from "@/layouts/PageShell";

export default function AuthLayout() {
  return (
    <PageShell>
      <Outlet />
    </PageShell>
  );
}
