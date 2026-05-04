export interface User {
  id: string;
  email: string;
  username: string;
  display_name: string | null;
  role_code: string;
  role_label: string;
  mfa_enabled: boolean;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface RegisterPayload {
  email: string;
  password: string;
  username: string;
  display_name?: string;
}

export interface ForgotPasswordPayload {
  email: string;
}

export interface ResetPasswordPayload {
  token: string;
  new_password: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user?: User;
}

export interface MfaRequiredResponse {
  mfa_required: boolean;
  mfa_session_token: string;
  expires_in: number;
}

export interface UserProfile {
  id: string;
  username: string;
  display_name: string | null;
  avatar_url: string | null;
  is_active: boolean;
}

export interface UserListItem {
  id: string;
  username: string;
  display_name: string | null;
}
