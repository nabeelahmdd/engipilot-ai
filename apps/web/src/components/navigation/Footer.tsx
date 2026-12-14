import { APP_NAME } from "../../constants/app.constants";

export default function Footer() {
  return (
    <footer className="border-top bg-body py-3">
      <div className="container text-center">
        <small className="text-body-secondary">
          © {new Date().getFullYear()} {APP_NAME}. All rights reserved.
        </small>
      </div>
    </footer>
  );
}
