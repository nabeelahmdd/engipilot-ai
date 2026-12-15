import Button from "@/components/common/Button";

interface SocialLoginButtonsProps {
  googleEnabled: boolean;
  loading?: boolean;
  onGoogleLogin: () => void;
}

export default function SocialLoginButtons({
  googleEnabled,
  loading = false,
  onGoogleLogin,
}: SocialLoginButtonsProps) {
  if (!googleEnabled) {
    return null;
  }

  return (
    <div className="mt-4">
      <div className="d-flex align-items-center gap-3 mb-3">
        <hr className="flex-grow-1" />

        <small className="text-body-secondary">or continue with</small>

        <hr className="flex-grow-1" />
      </div>

      <Button
        variant="outline-primary"
        fullWidth
        loading={loading}
        onClick={onGoogleLogin}
      >
        <i className="bi bi-google me-2" />
        Continue with Google
      </Button>
    </div>
  );
}
