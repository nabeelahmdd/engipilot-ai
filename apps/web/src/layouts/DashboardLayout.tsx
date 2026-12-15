import { Outlet } from "react-router";

import DashboardHeader from "@/components/navigation/DashboardHeader";
import Sidebar from "@/components/navigation/Sidebar";

export default function DashboardLayout() {
  return (
    <div className="cp-dashboard-shell">
      <Sidebar />

      <div className="cp-dashboard-main">
        <DashboardHeader />

        <main className="cp-dashboard-content">
          <Outlet />
        </main>

        <footer className="cp-dashboard-footer">CommercePilot AI</footer>
      </div>
    </div>
  );
}
