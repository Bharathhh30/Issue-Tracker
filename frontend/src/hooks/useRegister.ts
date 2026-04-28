import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { authService } from "../services/auth.service";

export const useRegister = () => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  const register = async (email: string, username: string, password: string) => {
    setLoading(true);
    setError(null);
    try {
      await authService.register(email, username, password);
      navigate("/login");
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : "Registration failed";
      setError(errorMessage);
    }
  };

  return { register, loading, error };
};
