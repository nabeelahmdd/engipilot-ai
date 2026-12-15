import type { AxiosRequestConfig } from "axios";
import { z } from "zod";

import { apiClient } from "@/services/apiClient";
import type { OTPMethod, AuthPurpose } from "@/types/auth.types";
import type { AuthCapabilities } from "@/types/auth.types";
import { parseCapabilities } from "@/utils/parseCapabilities";

const loginResponse = z.object({
  user_uuid: z.uuid(), session_uuid: z.uuid(), access_token: z.string().min(1),
  token_type: z.literal("bearer"), expires_in: z.number().int().positive(),
  csrf_token: z.string().nullable().optional(),
});
const challengeResponse = z.object({ challenge_id: z.uuid(), message: z.string() });
const registerResponse = z.object({ user_uuid: z.uuid(), email_verification_required: z.boolean() });
const messageResponse = z.object({ message: z.string() });

export type LoginResult = z.infer<typeof loginResponse>;
export type ChallengeResult = z.infer<typeof challengeResponse>;

const options = (signal?: AbortSignal): AxiosRequestConfig => ({ signal });

export const authService = {
  async capabilities(signal?: AbortSignal): Promise<AuthCapabilities> {
    const { data } = await apiClient.get<unknown>("/auth/capabilities", options(signal));
    return parseCapabilities(data);
  },
  async loginEmail(email: string, password: string, signal?: AbortSignal): Promise<LoginResult> {
    const { data } = await apiClient.post<unknown>("/auth/login", { email, password }, options(signal));
    return loginResponse.parse(data);
  },
  async loginMobile(mobile: string, password: string, signal?: AbortSignal): Promise<LoginResult> {
    const { data } = await apiClient.post<unknown>("/auth/mobile-password/login", { mobile, password }, options(signal));
    return loginResponse.parse(data);
  },
  async register(payload: { email: string; password: string; confirm_password: string; first_name?: string; last_name?: string }, signal?: AbortSignal) {
    const { data } = await apiClient.post<unknown>("/auth/register", payload, options(signal));
    return registerResponse.parse(data);
  },
  async verifyEmail(token: string, signal?: AbortSignal) {
    const { data } = await apiClient.post<unknown>("/auth/verify-email", { token }, options(signal));
    return z.object({ user_uuid: z.uuid(), email_verified: z.boolean() }).parse(data);
  },
  async resendVerification(email: string, signal?: AbortSignal) {
    const { data } = await apiClient.post<unknown>("/auth/resend-verification", { email }, options(signal));
    return messageResponse.parse(data);
  },
  async forgotPassword(email: string, signal?: AbortSignal) {
    const { data } = await apiClient.post<unknown>("/auth/forgot-password", { email }, options(signal));
    return messageResponse.parse(data);
  },
  async resetPassword(payload: { token: string; new_password: string; confirm_password: string }, signal?: AbortSignal) {
    const { data } = await apiClient.post<unknown>("/auth/reset-password", payload, options(signal));
    return messageResponse.parse(data);
  },
  async requestOtp(method: OTPMethod, purpose: AuthPurpose, recipient: string, signal?: AbortSignal): Promise<ChallengeResult> {
    const path = `/auth/${method === "email_otp" ? "email-otp" : "mobile-otp"}${purpose === "register" ? "/register" : ""}/request`;
    const key = method === "email_otp" ? "email" : "mobile";
    const { data } = await apiClient.post<unknown>(path, { [key]: recipient }, options(signal));
    return challengeResponse.parse(data);
  },
  async verifyOtp(method: OTPMethod, purpose: AuthPurpose, recipient: string, challenge_id: string, code: string, signal?: AbortSignal): Promise<LoginResult> {
    const path = `/auth/${method === "email_otp" ? "email-otp" : "mobile-otp"}${purpose === "register" ? "/register" : ""}/verify`;
    const key = method === "email_otp" ? "email" : "mobile";
    const { data } = await apiClient.post<unknown>(path, { [key]: recipient, challenge_id, code }, options(signal));
    return loginResponse.parse(data);
  },
  async startGoogle(signal?: AbortSignal) {
    const { data } = await apiClient.post<unknown>("/auth/google/start", {}, options(signal));
    const result = z.object({ authorization_url: z.url() }).parse(data);
    const url = new URL(result.authorization_url);
    if (url.protocol !== "https:" || url.hostname !== "accounts.google.com") {
      throw new Error("Google sign-in destination could not be verified.");
    }
    return result;
  },
  async finishGoogle(code: string, state: string, signal?: AbortSignal): Promise<LoginResult> {
    const { data } = await apiClient.post<unknown>("/auth/google/callback", { code, state }, options(signal));
    return loginResponse.parse(data);
  },
};
