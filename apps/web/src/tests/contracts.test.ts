import { describe, expect, it } from "vitest";

import { parseCapabilities } from "@/utils/parseCapabilities";
import { otpSchema, passwordRegisterSchema } from "@/schemas/auth.schemas";

const capabilities = {
  login_methods: ["email_password", "google"],
  registration_methods: ["email_password"],
  public_registration: true,
  password_reset: true,
  password_change: true,
};

describe("public contract validation", () => {
  it("keeps backend method order and accepts Google-only mode", () => {
    expect(parseCapabilities(capabilities).login_methods).toEqual(["email_password", "google"]);
    expect(parseCapabilities({ ...capabilities, login_methods: ["google"], registration_methods: [] }).login_methods).toEqual(["google"]);
  });

  it("fails closed on malformed or unsupported methods", () => {
    expect(() => parseCapabilities({ ...capabilities, login_methods: ["apple"] })).toThrow();
    expect(() => parseCapabilities({ ...capabilities, registration_methods: ["mobile_password"] })).toThrow();
    expect(() => parseCapabilities({ ...capabilities, password_reset: "yes" })).toThrow();
  });

  it("keeps leading zero in OTP codes", () => {
    expect(otpSchema.parse({ code: "001234" }).code).toBe("001234");
    expect(otpSchema.safeParse({ code: "12345" }).success).toBe(false);
  });

  it("checks registration password agreement", () => {
    const values = { email: "test@example.invalid", first_name: "", last_name: "", password: "longpassword", confirm_password: "differentpassword" };
    expect(passwordRegisterSchema.safeParse(values).success).toBe(false);
    expect(passwordRegisterSchema.safeParse({ ...values, confirm_password: values.password }).success).toBe(true);
  });
});
