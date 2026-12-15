import { afterEach, describe, expect, it, vi } from "vitest";

vi.mock("@/services/apiClient", () => ({ apiClient: { post: vi.fn() } }));
import { apiClient } from "@/services/apiClient";
import { authService } from "@/services/auth.service";

const post = vi.mocked(apiClient.post);
const challenge = { challenge_id: "00000000-0000-4000-8000-000000000003", message: "If eligible, a code will be sent." };

afterEach(() => post.mockReset());

describe("OTP service contract", () => {
  it("uses separate registration path and mobile payload", async () => {
    post.mockResolvedValue({ data: challenge });
    await authService.requestOtp("mobile_otp", "register", "+919876543210");
    expect(post).toHaveBeenCalledWith(
      "/auth/mobile-otp/register/request", { mobile: "+919876543210" }, { signal: undefined },
    );
  });

  it("sends a string code and the issued challenge to login verification", async () => {
    post.mockResolvedValue({ data: {
      user_uuid: "00000000-0000-4000-8000-000000000001",
      session_uuid: "00000000-0000-4000-8000-000000000002",
      access_token: "test-access", token_type: "bearer", expires_in: 600,
      csrf_token: "test-csrf",
    } });
    await authService.verifyOtp("email_otp", "login", "test@example.invalid", challenge.challenge_id, "001234");
    expect(post).toHaveBeenCalledWith(
      "/auth/email-otp/verify",
      { email: "test@example.invalid", challenge_id: challenge.challenge_id, code: "001234" },
      { signal: undefined },
    );
  });
});
