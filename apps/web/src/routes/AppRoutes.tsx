import { Route, Routes } from "react-router";

import AuthLayout from "@/layouts/AuthLayout";
import PublicLayout from "@/layouts/PublicLayout";

import NotFound from "@/pages/errors/NotFound";
import Home from "@/pages/public/Home";

import ForgotPassword from "@/pages/auth/ForgotPassword";
import Login from "@/pages/auth/Login";
import Register from "@/pages/auth/Register";
import ResetPassword from "@/pages/auth/ResetPassword";
import VerifyEmail from "@/pages/auth/VerifyEmail";

import { PATHS } from "@/routes/paths";

export default function AppRoutes() {
  return (
    <Routes>
      <Route element={<PublicLayout />}>
        <Route index element={<Home />} />

        <Route path="*" element={<NotFound />} />
      </Route>

      <Route element={<AuthLayout />}>
        <Route path={PATHS.LOGIN} element={<Login />} />

        <Route path={PATHS.REGISTER} element={<Register />} />

        <Route path={PATHS.VERIFY_EMAIL} element={<VerifyEmail />} />

        <Route path={PATHS.FORGOT_PASSWORD} element={<ForgotPassword />} />

        <Route path={PATHS.RESET_PASSWORD} element={<ResetPassword />} />
      </Route>
    </Routes>
  );
}
