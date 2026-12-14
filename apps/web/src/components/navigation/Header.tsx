import type { ReactNode } from "react";
import { APP_NAME } from "../../constants/app.constants";

interface HeaderProps {
  navigation?: ReactNode;
}

export default function Header({ navigation }: HeaderProps) {
  return (
    <header className="navbar border-bottom bg-body">
      <div className="container">
        <span className="navbar-brand fw-bold">
          <i className="bi bi-box-seam me-2" />
          {APP_NAME}
        </span>

        <nav
          className="d-flex align-items-center gap-3"
          aria-label="Main navigation"
        >
          {navigation}
        </nav>
      </div>
    </header>
  );
}
