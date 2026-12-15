import ThemeToggle from "@/components/navigation/ThemeToggle";
import { useNavigate } from "react-router";
import { useState } from "react";
import useSession from "@/hooks/useSession";
import { PATHS } from "@/routes/paths";
import { useAppSelector } from "@/store/hooks";

export default function DashboardHeader() {
  const user = useAppSelector((state) => state.auth.user);
  const [busy, setBusy] = useState(false);
  const { logout } = useSession();
  const navigate = useNavigate();
  async function signOut() {
    setBusy(true);
    const confirmed = await logout();
    navigate(PATHS.LOGIN, { replace: true, state: { logoutFailed: !confirmed } });
  }
  return (
    <header className="cp-dashboard-header">
      <div>
        <span className="fw-semibold">CommercePilot Workspace</span>
      </div>

      <div className="d-flex align-items-center gap-3">
        <span className="cp-workspace-status">{user?.email ?? user?.mobile ?? "Account"}</span>
        <ThemeToggle />

        <div className="cp-user-avatar">
          <i className="bi bi-person" aria-hidden="true" />
        </div>
        <button type="button" className="btn btn-outline-primary btn-sm" disabled={busy} onClick={signOut}>Sign out</button>
      </div>
    </header>
  );
}
