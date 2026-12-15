export interface Profile {
  user_uuid: string;
  email: string | null;
  mobile: string | null;
  first_name: string | null;
  last_name: string | null;
  is_email_verified: boolean;
  is_mobile_verified: boolean;
  is_staff: boolean;
}
