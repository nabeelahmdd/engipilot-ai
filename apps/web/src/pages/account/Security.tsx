import PasswordInput from "@/components/auth/PasswordInput";
import Button from "@/components/common/Button";

export default function Security() {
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

        <form onSubmit={(event) => event.preventDefault()}>
          <fieldset disabled>
            <PasswordInput
              label="Current password"
              name="current_password"
              autoComplete="current-password"
              required
            />

            <PasswordInput
              label="New password"
              name="new_password"
              autoComplete="new-password"
              required
            />

            <PasswordInput
              label="Confirm password"
              name="confirm_password"
              autoComplete="new-password"
              required
            />

            <div className="d-flex justify-content-end">
              <Button type="submit">Update password</Button>
            </div>
          </fieldset>
        </form>

        <p className="mt-3 mb-0 small">
          Password management will be available after authentication is
          connected.
        </p>
      </section>
    </>
  );
}
