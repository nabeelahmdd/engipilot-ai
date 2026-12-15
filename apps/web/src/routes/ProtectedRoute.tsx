import { Navigate, Outlet, useLocation } from "react-router";
import { PATHS } from "@/routes/paths";
import { useAppSelector } from "@/store/hooks";

export default function ProtectedRoute() {
  const user = useAppSelector((state) => state.auth.user);
  const location = useLocation();
  if (!user) {
    return <Navigate to={PATHS.LOGIN} replace state={{ from: `${location.pathname}${location.search}` }} />;
  }
  return <Outlet />;
}
