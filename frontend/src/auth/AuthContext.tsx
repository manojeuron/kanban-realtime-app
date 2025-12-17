import { createContext, useContext, useEffect, useState, ReactNode } from "react";
import { useNavigate } from "react-router-dom";
import api from "../api/axios";

type User = {
  email: string;
};

type AuthContextType = {
  user: User | null;
  token: string | null;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
};

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider = ({ children }: { children: ReactNode }) => {
  const navigate = useNavigate();

  const [token, setToken] = useState<string | null>(
    localStorage.getItem("token")
  );
  const [user, setUser] = useState<User | null>(null);

  // 🔁 Restore user on refresh if token exists
  useEffect(() => {
    const fetchMe = async () => {
      try {
        if (token) {
          const res = await api.get("/api/auth/me");
          setUser(res.data);
        }
      } catch {
        logout(); // invalid/expired token
      }
    };

    fetchMe();
  }, [token]);

  const login = async (email: string, password: string) => {
    const res = await api.post("/api/auth/login", {
      email,
      password,
    });

    localStorage.setItem("token", res.data.access_token);
    setToken(res.data.access_token);

    const me = await api.get("/api/auth/me");
    setUser(me.data);

    navigate("/boards", { replace: true });
  };

  const logout = () => {
    localStorage.removeItem("token");
    setToken(null);
    setUser(null);

    // ✅ Correct navigation
    navigate("/login", { replace: true });
  };

  return (
    <AuthContext.Provider value={{ user, token, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be inside AuthProvider");
  return ctx;
};
