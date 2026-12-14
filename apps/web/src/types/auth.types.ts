export interface Credentials {
  access: string;
  csrf: string | null;
}

export interface LoginResponse {
  access_token: string;
  csrf_token: string | null;
}
