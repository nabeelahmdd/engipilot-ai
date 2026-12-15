import { useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";

import Button from "@/components/common/Button";
import Input from "@/components/common/Input";
import Alert from "@/components/common/Alert";
import { profileSchema } from "@/schemas/auth.schemas";
import { profileService } from "@/services/profile.service";
import { normalizeApiError } from "@/services/apiClient";
import { useAppDispatch, useAppSelector } from "@/store/hooks";
import { setUser } from "@/store/authSlice";
import { sessionService } from "@/services/session.service";

export default function Profile() {
  const user = useAppSelector((state) => state.auth.user);
  const dispatch = useAppDispatch();
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<{
    first_name: string; last_name: string;
  }>({ resolver: zodResolver(profileSchema), defaultValues: {
    first_name: user?.first_name ?? "", last_name: user?.last_name ?? "",
  } });
  async function submit(values: { first_name: string; last_name: string }) {
    setNotice(""); setError("");
    const version = sessionService.version();
    try {
      const profile = await profileService.update({
        first_name: values.first_name || null, last_name: values.last_name || null,
      });
      if (sessionService.version() !== version) return;
      dispatch(setUser(profile));
      setNotice("Profile updated.");
    } catch (issue) { setError(normalizeApiError(issue).message); }
  }
  return (
    <>
      <div className="cp-page-heading">
        <h1>My profile</h1>

        <p>Manage your personal information.</p>
      </div>

      <section className="cp-account-panel">
        <div className="cp-profile-header">
          <div className="cp-profile-avatar">
            <i className="bi bi-person" aria-hidden="true" />
          </div>

          <div>
            <h2>Personal information</h2>

            <p className="mb-0">Your account details</p>
          </div>
        </div>

        <form onSubmit={handleSubmit(submit)} noValidate>
          {notice && <Alert variant="success">{notice}</Alert>}
          {error && <Alert>{error}</Alert>}
          <div className="row">
            <div className="col-12 col-md-6">
              <Input
                label="First name"
                {...register("first_name")}
                error={errors.first_name?.message}
                autoComplete="given-name"
              />
            </div>

            <div className="col-12 col-md-6">
              <Input
                label="Last name"
                {...register("last_name")}
                error={errors.last_name?.message}
                autoComplete="family-name"
              />
            </div>
          </div>

          <Input
            label="Email address"
            name="email"
            type="email"
            value={user?.email ?? ""}
            disabled
          />

          <Input
            label="Mobile number"
            name="mobile"
            type="tel"
            value={user?.mobile ?? ""}
            disabled
          />

          <div className="d-flex justify-content-end">
            <Button type="submit" loading={isSubmitting}>
              Save changes
            </Button>
          </div>
        </form>
      </section>
    </>
  );
}
