import { useState } from "react";
import { useNavigate } from "react-router";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";

import PasswordInput from "@/components/auth/PasswordInput";
import Button from "@/components/common/Button";
import Alert from "@/components/common/Alert";
import { changePasswordSchema } from "@/schemas/auth.schemas";
import { profileService } from "@/services/profile.service";
import { normalizeApiError } from "@/services/apiClient";
import { useAppSelector } from "@/store/hooks";
import { PATHS } from "@/routes/paths";

export default function Security() {
  const allowed = useAppSelector((state) => state.auth.capabilities?.password_change ?? false);
  const [error, setError] = useState("");
  const navigate = useNavigate();
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<{
    current_password: string; new_password: string; confirm_password: string;
  }>({ resolver: zodResolver(changePasswordSchema) });
  async function submit(values: { current_password: string; new_password: string; confirm_password: string }) {
    setError("");
    try {
      await profileService.changePassword(values);
      navigate(PATHS.LOGIN, { replace: true, state: { passwordChanged: true } });
    } catch (issue) { setError(normalizeApiError(issue).message); }
  }
  return (
    <>
      <div className="cp-page-heading">
        <h1>Security</h1>

        <p>Manage your account security settings.</p>
      </div>

      <section className="cp-account-panel">
        <div className="mb-4">
          <h2>Change password</h2>

          <p className="mb-0">
            Update your password to keep your account secure.
          </p>
        </div>

        {error && <Alert>{error}</Alert>}
        <form onSubmit={handleSubmit(submit)} noValidate>
          <fieldset disabled={!allowed || isSubmitting}>
            <PasswordInput
              label="Current password"
              {...register("current_password")}
              error={errors.current_password?.message}
              autoComplete="current-password"
              required
            />

            <PasswordInput
              label="New password"
              {...register("new_password")}
              error={errors.new_password?.message}
              autoComplete="new-password"
              required
            />

            <PasswordInput
              label="Confirm password"
              {...register("confirm_password")}
              error={errors.confirm_password?.message}
              autoComplete="new-password"
              required
            />

            <div className="d-flex justify-content-end">
              <Button type="submit" loading={isSubmitting}>Update password</Button>
            </div>
          </fieldset>
        </form>

        {!allowed && <p className="mt-3 mb-0 small">Password change is unavailable for this account configuration.</p>}
      </section>
    </>
  );
}
