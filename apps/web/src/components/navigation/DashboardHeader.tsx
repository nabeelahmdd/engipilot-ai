export default function DashboardHeader() {
  return (
    <header className="cp-dashboard-header">
      <div>
        <span className="fw-semibold">CommercePilot Workspace</span>
      </div>

      <div className="d-flex align-items-center gap-3">
        <span className="cp-workspace-status">UI preview</span>

        <div className="cp-user-avatar">
          <i className="bi bi-person" aria-hidden="true" />
        </div>
      </div>
    </header>
  );
}
