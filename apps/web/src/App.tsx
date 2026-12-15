import AppRoutes from "@/routes/AppRoutes";
import { useEffect } from "react";
import { useAppDispatch } from "@/store/hooks";
import { clearUser } from "@/store/authSlice";
import { sessionService } from "@/services/session.service";

export default function App() {
  const dispatch = useAppDispatch();
  useEffect(() => sessionService.subscribe(() => {
    if (!sessionService.hasSession()) dispatch(clearUser());
  }), [dispatch]);
  return <AppRoutes />;
}
