import { create } from "zustand";

interface MfaState {
  mfaSessionToken: string | null;
  mfaExpiresAt: number | null;
  setMfaSession: (token: string, expiresIn: number) => void;
  clearMfaSession: () => void;
  isMfaSessionValid: () => boolean;
}

export const useMfaStore = create<MfaState>((set, get) => ({
  mfaSessionToken: null,
  mfaExpiresAt: null,
  setMfaSession: (token, expiresIn) =>
    set({
      mfaSessionToken: token,
      mfaExpiresAt: Date.now() + expiresIn * 1000,
    }),
  clearMfaSession: () => set({ mfaSessionToken: null, mfaExpiresAt: null }),
  isMfaSessionValid: () => {
    const { mfaSessionToken, mfaExpiresAt } = get();
    if (!mfaSessionToken || !mfaExpiresAt) return false;
    return Date.now() < mfaExpiresAt;
  },
}));
