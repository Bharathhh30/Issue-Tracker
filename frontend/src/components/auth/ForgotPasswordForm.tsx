import type React from "react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { useForgotPassword } from "../../hooks/useForgotPassword";

export const ForgotPasswordForm: React.FC = () => {
  const [email, setEmail] = useState("");
  const { forgotPassword, loading, success, error } = useForgotPassword();

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    forgotPassword(email);
  };

  return (
    <form onSubmit={handleSubmit}>
      {error && <div className="error">{error}</div>}
      {success && <div className="success">Reset link sent! Check your email.</div>}
      <p>Enter your email to receive a password reset link.</p>
      <input
        type="email"
        placeholder="Email"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        required
      />
      <button type="submit" disabled={loading || success}>
        {loading ? "Sending..." : "Send Reset Link"}
      </button>
      <div className="auth-links">
        <Link to="/login">Back to Login</Link>
      </div>
    </form>
  );
};
