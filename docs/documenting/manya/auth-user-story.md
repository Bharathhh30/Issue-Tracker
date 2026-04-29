# User Story: Auth UI — Register, Login, Forgot Password

## Overview

Implements the full authentication UI for the Issue Tracker frontend (Sprint 1).
Covers Registration, Login, Forgot Password, and Reset Password flows, integrated
with the FastAPI auth-service (RS256 JWT, httpOnly refresh cookie).

---

## File Structure

```
frontend/src/
├── components/auth/
│   ├── AuthLayout.tsx          # shared two-panel page wrapper
│   ├── LoginForm.tsx           # login form
│   ├── RegisterForm.tsx        # registration form
│   ├── ForgotPasswordForm.tsx  # request password reset
│   └── ResetPasswordForm.tsx   # confirm new password via token
├── pages/auth/
│   ├── LoginPage.tsx
│   ├── RegisterPage.tsx
│   ├── ForgotPasswordPage.tsx
│   └── ResetPasswordPage.tsx
├── hooks/
│   ├── useAuthInit.ts          # silent refresh on app mount
│   ├── useLogin.ts
│   ├── useRegister.ts
│   ├── useForgotPassword.ts
│   └── useResetPassword.ts
├── store/
│   └── authStore.ts            # Zustand in-memory token store
├── lib/
│   └── api-client.ts           # Axios instance + interceptors
├── services/
│   └── auth.service.ts         # API call wrappers
├── types/
│   └── auth.ts                 # shared TypeScript interfaces
└── router/
    ├── index.tsx               # route definitions
    └── AuthGuard.tsx           # protects authenticated routes
```

---

## Architecture

### 1. Token Storage — Zustand (in-memory)

`store/authStore.ts` holds:
- `accessToken` — JWT access token (never written to localStorage)
- `isInitialized` — true once the startup refresh attempt completes
- `setAccessToken`, `clearAuth`, `setInitialized` — state actions

Access tokens live only in memory. On page reload they are silently
restored via the httpOnly refresh cookie (see `useAuthInit`).

### 2. API Client — `lib/api-client.ts`

Axios instance configured with `withCredentials: true` (sends the
httpOnly `refresh_token` cookie automatically).

**Request interceptor**: reads `accessToken` from Zustand and attaches
`Authorization: Bearer <token>` to every request.

**Response interceptor**: on 401 (expired token), calls
`POST /api/v1/auth/refresh`, stores the new token, and retries the
original request. Concurrent requests during a refresh are queued.
Auth endpoints (`/auth/login`, `/auth/register`, `/auth/refresh`) are
excluded from retry to prevent infinite loops.

Exports two helpers:
- `getApiError(err, fallback)` — extracts FastAPI `detail` string or
  Pydantic validation message from the error response body
- `getApiStatus(err)` — returns the HTTP status code

### 3. Session Persistence — `hooks/useAuthInit.ts`

Called once in `App.tsx` on mount. Calls `POST /api/v1/auth/refresh`.
- Success → stores new access token in Zustand, user stays logged in
- Failure → store stays empty, `isInitialized` is set to true

`AuthGuard` shows a spinner while `isInitialized` is false, then either
renders the protected route or redirects to `/login`.

### 4. Hooks

| Hook | Responsibility |
| :--- | :--- |
| `useLogin` | Calls login API, stores token, navigates to `/`. On 401/422 sets `fieldErrors.password`. |
| `useRegister` | Calls register API, navigates to `/login`. On 409 sets `fieldErrors.email`. On 422 routes error to matching field. |
| `useForgotPassword` | Calls forgot-password API, exposes `isSuccess` for success state UI. |
| `useResetPassword` | Calls reset-password API, exposes `isSuccess`; form auto-redirects to `/login` after 2 s. |

All hooks expose `{ isLoading, error, fieldErrors? }` consumed directly
by the form components.

### 5. Form Components

All forms use `react-hook-form` + `zod` for client-side validation.

**Registration password rules (client-side)**:
- Min 10 characters
- At least one uppercase letter
- At least one lowercase letter
- At least one number
- At least one special character

**Placeholders** on every input field guide the user.

**Error display**:
- Field-level errors (Zod or API) shown inline directly below the input
- General API errors shown as a banner at the top of the form

**Accessibility**: every `<label>` has `htmlFor` linked to its input `id`.

### 6. Routing

| Path | Component | Protected |
| :--- | :--- | :--- |
| `/` | Dashboard (placeholder) | ✅ AuthGuard |
| `/login` | LoginPage | ❌ |
| `/register` | RegisterPage | ❌ |
| `/forgot-password` | ForgotPasswordPage | ❌ |
| `/reset-password?token=...` | ResetPasswordPage | ❌ |
| `*` | 404 page | ❌ |

---

## Integration with Backend

| Frontend action | Backend endpoint | Notes |
| :--- | :--- | :--- |
| Login | `POST /api/v1/auth/login` | Returns `access_token` in body; sets `refresh_token` httpOnly cookie |
| Register | `POST /api/v1/auth/register` | 409 on duplicate email |
| Silent refresh | `POST /api/v1/auth/refresh` | Uses cookie; returns new `access_token` |
| Forgot password | `POST /api/v1/auth/password-reset` | Sends reset email |
| Reset password | `POST /api/v1/auth/password-reset/confirm` | Body: `{ token, new_password }` |
| Logout | `POST /api/v1/auth/logout` | Clears cookie; frontend clears Zustand |

---

## Acceptance Criteria Status

| Requirement | Status |
| :--- | :--- |
| Registration form with email and password | ✅ |
| Client-side validation (email format, password rules) | ✅ |
| Submit calls registration API | ✅ |
| Error messages shown for invalid input or API failure | ✅ |
| Login form with email and password | ✅ |
| Submit calls login API | ✅ |
| JWT token stored securely on success | ✅ (Zustand only, never localStorage) |
| Redirect after successful login | ✅ |
| Error handling for invalid credentials | ✅ (inline under password field) |
| Forgot password page with email input | ✅ |
| Request reset calls API | ✅ |
| Reset password page with token + new password | ✅ |
| Validation and error handling | ✅ |
| Authorization header sent with API requests | ✅ (Axios interceptor) |
| User redirected to login if unauthenticated | ✅ (AuthGuard) |
| Loading and error states handled | ✅ |
| Session persists across page reload | ✅ (silent refresh via httpOnly cookie) |

---

*Last updated: April 29, 2026 by Manya Gupta*
