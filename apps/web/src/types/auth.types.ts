export interface Credentials {
  access: string;
  csrf: string | null;
}

export interface LoginResponse {
  access_token: string;
  csrf_token: string | null;
}

export type PasswordMethod = "email_password" | "mobile_password";

export type OTPMethod = "email_otp" | "mobile_otp";

export type FormMethod = PasswordMethod | OTPMethod;

export type AuthMethod = FormMethod | "google";

export type RegistrationMethod = "email_password" | OTPMethod;

export type AuthPurpose = "login" | "register";

export interface AuthCapabilities {
  login_methods: AuthMethod[];
  registration_methods: RegistrationMethod[];

  public_registration: boolean;
  password_reset: boolean;
  password_change: boolean;
}
