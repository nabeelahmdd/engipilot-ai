import Button from "@/components/common/Button";
import Input from "@/components/common/Input";

export default function Profile() {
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

        <form onSubmit={(event) => event.preventDefault()}>
          <div className="row">
            <div className="col-12 col-md-6">
              <Input
                label="First name"
                name="first_name"
                autoComplete="given-name"
              />
            </div>

            <div className="col-12 col-md-6">
              <Input
                label="Last name"
                name="last_name"
                autoComplete="family-name"
              />
            </div>
          </div>

          <Input
            label="Email address"
            name="email"
            type="email"
            placeholder="Available after sign in"
            disabled
          />

          <Input
            label="Mobile number"
            name="mobile"
            type="tel"
            placeholder="Available after sign in"
            disabled
          />

          <div className="d-flex justify-content-end">
            <Button type="submit" disabled>
              Save changes
            </Button>
          </div>
        </form>
      </section>
    </>
  );
}
