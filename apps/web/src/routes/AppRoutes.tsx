import { Navigate, Route, Routes } from "react-router";

import AuthLayout from "@/layouts/AuthLayout";
import DashboardLayout from "@/layouts/DashboardLayout";
import PublicLayout from "@/layouts/PublicLayout";

import NotFound from "@/pages/errors/NotFound";
import Home from "@/pages/public/Home";

import ForgotPassword from "@/pages/auth/ForgotPassword";
import Login from "@/pages/auth/Login";
import Register from "@/pages/auth/Register";
import ResetPassword from "@/pages/auth/ResetPassword";
import VerifyEmail from "@/pages/auth/VerifyEmail";
import OAuthCallback from "@/pages/auth/OAuthCallback";

import Profile from "@/pages/account/Profile";
import Security from "@/pages/account/Security";
import Dashboard from "@/pages/dashboard/Dashboard";

import { PATHS } from "@/routes/paths";
import ProtectedRoute from "@/routes/ProtectedRoute";
import GuestRoute from "@/routes/GuestRoute";

export default function AppRoutes() {
  return (
    <Routes>
      {/* Public routes */}
      <Route element={<PublicLayout />}>
        <Route index element={<Home />} />
        <Route path="*" element={<NotFound />} />
      </Route>

      {/* Authentication routes */}
      <Route element={<AuthLayout />}>
        <Route element={<GuestRoute />}>
          <Route path={PATHS.LOGIN} element={<Login />} />
          <Route path={PATHS.REGISTER} element={<Register />} />
        </Route>

        <Route path={PATHS.VERIFY_EMAIL} element={<VerifyEmail />} />

        <Route path={PATHS.FORGOT_PASSWORD} element={<ForgotPassword />} />

        <Route path={PATHS.RESET_PASSWORD} element={<ResetPassword />} />
        <Route path={PATHS.GOOGLE_CALLBACK} element={<OAuthCallback />} />
      </Route>

      <Route element={<ProtectedRoute />}>
      <Route element={<DashboardLayout />}>
        <Route path={PATHS.DASHBOARD} element={<Dashboard />} />

        <Route path={PATHS.PROFILE} element={<Profile />} />

        <Route path={PATHS.SECURITY} element={<Security />} />

        <Route
          path={PATHS.ACCOUNT}
          element={<Navigate to={PATHS.PROFILE} replace />}
        />
      </Route>
      </Route>
    </Routes>
  );
}
