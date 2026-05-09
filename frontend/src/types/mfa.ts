export interface MfaSetupResponse {
  secret: string;
  otpauth_uri: string;
}

export interface MfaVerifySetupPayload {
  code: string;
}

export interface MfaChallengePayload {
  mfa_session_token: string;
  code: string;
}

export interface MfaDisablePayload {
  password: string;
  code: string;
}

export interface MfaRequiredResponse {
  mfa_required: boolean;
  mfa_session_token: string;
  expires_in: number;
}
