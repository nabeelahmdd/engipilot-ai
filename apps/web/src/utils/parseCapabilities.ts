import type { AuthCapabilities, AuthMethod, RegistrationMethod } from "@/types/auth.types";

const LOGIN_METHODS: readonly AuthMethod[] = [
  "email_password", "email_otp", "mobile_password", "mobile_otp", "google",
];
const REGISTRATION_METHODS: readonly RegistrationMethod[] = [
  "email_password", "email_otp", "mobile_otp",
];

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isMethodList<T extends string>(
  value: unknown,
  allowed: readonly T[],
): value is T[] {
  return Array.isArray(value) && value.every(
    (item: unknown) => typeof item === "string" && allowed.includes(item as T),
  );
}

export function parseCapabilities(value: unknown): AuthCapabilities {
  if (!isRecord(value) ||
      !isMethodList(value.login_methods, LOGIN_METHODS) ||
      !isMethodList(value.registration_methods, REGISTRATION_METHODS) ||
      typeof value.public_registration !== "boolean" ||
      typeof value.password_reset !== "boolean" ||
      typeof value.password_change !== "boolean") {
    throw new Error("Authentication options could not be verified. Please retry.");
  }

  return {
    login_methods: value.login_methods,
    registration_methods: value.registration_methods,
    public_registration: value.public_registration,
    password_reset: value.password_reset,
    password_change: value.password_change,
  };
}
