import { Link, NavLink } from "react-router";

import { PATHS } from "@/routes/paths";

const NAVIGATION = [
  {
    title: "Workspace",
    items: [
      {
        label: "Dashboard",
        path: PATHS.DASHBOARD,
        icon: "bi-grid",
      },
    ],
  },
  {
    title: "Account",
    items: [
      {
        label: "Profile",
        path: PATHS.PROFILE,
        icon: "bi-person",
      },
      {
        label: "Security",
        path: PATHS.SECURITY,
        icon: "bi-shield-check",
      },
    ],
  },
];

export default function Sidebar() {
  return (
    <aside className="cp-sidebar">
      <Link to={PATHS.DASHBOARD} className="cp-sidebar-brand">
        <span className="cp-sidebar-logo">✦</span>
        commercepilot
      </Link>

      <nav className="cp-sidebar-nav" aria-label="Workspace navigation">
        {NAVIGATION.map((group) => (
          <div key={group.title} className="cp-nav-group">
            <p className="cp-nav-title">{group.title}</p>

            {group.items.map((item) => (
              <NavLink
                key={item.path}
                to={item.path}
                end
                className={({ isActive }) =>
                  `cp-nav-link ${isActive ? "active" : ""}`
                }
              >
                <i className={`bi ${item.icon}`} aria-hidden="true" />

                <span>{item.label}</span>
              </NavLink>
            ))}
          </div>
        ))}
      </nav>

      <div className="cp-sidebar-footer">CommercePilot AI</div>
    </aside>
  );
}
