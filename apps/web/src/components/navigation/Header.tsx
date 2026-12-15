import { Link } from "react-router";

import { PATHS } from "@/routes/paths";

export default function Header() {
  return (
    <header className="masthead">
      <Link className="wordmark" to={PATHS.HOME}>
        <span className="logo">✦</span>
        commercepilot
      </Link>

      <span className="secure">
        <i />
        Secure workspace
      </span>
    </header>
  );
}
