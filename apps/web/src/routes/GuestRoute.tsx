import { Navigate, Outlet } from "react-router";
import { PATHS } from "@/routes/paths";
import { useAppSelector } from "@/store/hooks";

export default function GuestRoute() {
  const user = useAppSelector((state) => state.auth.user);
  return user ? <Navigate to={PATHS.DASHBOARD} replace /> : <Outlet />;
}
