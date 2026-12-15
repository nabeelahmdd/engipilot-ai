import { z } from "zod";

const email = z.email().max(320);
const mobile = z.string().regex(/^\+[1-9][0-9]{7,14}$/, "Enter a mobile number in +country format.");
const currentPassword = z.string().min(1, "Enter your password.").max(128);
const newPassword = z.string().min(8, "Use at least 8 characters.").max(128);
const name = z.string().max(100);
const code = z.string().regex(/^[0-9]{6}$/, "Enter the six-digit code.");

export const emailLoginSchema = z.object({ identifier: email, password: currentPassword });
export const mobileLoginSchema = z.object({ identifier: mobile, password: currentPassword });
export const passwordRegisterSchema = z.object({
  first_name: name,
  last_name: name,
  email,
  password: newPassword,
  confirm_password: z.string(),
}).refine((values) => values.password === values.confirm_password, {
  path: ["confirm_password"], message: "Passwords do not match.",
});
export const emailRecipientSchema = z.object({ recipient: email });
export const mobileRecipientSchema = z.object({ recipient: mobile });
export const otpSchema = z.object({ code });
export const forgotPasswordSchema = z.object({ email });
export const resetPasswordSchema = z.object({
  token: z.string().min(16).max(512),
  new_password: newPassword,
  confirm_password: z.string(),
}).refine((values) => values.new_password === values.confirm_password, {
  path: ["confirm_password"], message: "Passwords do not match.",
});
export const profileSchema = z.object({ first_name: name, last_name: name });
export const changePasswordSchema = z.object({
  current_password: currentPassword,
  new_password: newPassword,
  confirm_password: z.string(),
}).refine((values) => values.new_password === values.confirm_password, {
  path: ["confirm_password"], message: "Passwords do not match.",
});
