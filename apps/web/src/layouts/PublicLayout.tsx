import { Outlet } from "react-router";

import PageShell from "@/layouts/PageShell";

export default function PublicLayout() {
  return (
    <PageShell>
      <Outlet />
    </PageShell>
  );
}
