import { APP_NAME } from "@/constants/app.constants";

export default function Footer() {
  return (
    <footer className="page-bottom">
      <span>{APP_NAME}</span>

      <span>Thoughtful commerce starts here</span>
    </footer>
  );
}
