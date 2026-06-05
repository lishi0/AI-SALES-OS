"use client";

import { createContext, useContext, useEffect, useMemo, useState } from "react";

import { AUTH_STORAGE_KEY, type AuthSession } from "@/lib/auth";
import { safeJsonParse } from "@/lib/utils";

type AuthContextValue = {
  session: AuthSession | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  isAdmin: boolean;
  login: (session: AuthSession) => void;
  logout: () => void;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [session, setSession] = useState<AuthSession | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const raw = window.localStorage.getItem(AUTH_STORAGE_KEY);
    if (!raw) {
      setIsLoading(false);
      return;
    }

    const parsed = safeJsonParse(raw);
    if (
      parsed &&
      typeof parsed.username === "string" &&
      typeof parsed.email === "string" &&
      typeof parsed.fullName === "string" &&
      typeof parsed.role === "string" &&
      typeof parsed.accessToken === "string" &&
      typeof parsed.loggedInAt === "string"
    ) {
      setSession({
        userId: typeof parsed.userId === "string" ? parsed.userId : null,
        username: parsed.username,
        email: parsed.email,
        fullName: parsed.fullName,
        role: parsed.role === "admin" ? "admin" : "user",
        accessToken: parsed.accessToken,
        loggedInAt: parsed.loggedInAt
      });
    } else {
      window.localStorage.removeItem(AUTH_STORAGE_KEY);
    }

    setIsLoading(false);
  }, []);

  function login(nextSession: AuthSession) {
    setSession(nextSession);
    window.localStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify(nextSession));
  }

  function logout() {
    setSession(null);
    window.localStorage.removeItem(AUTH_STORAGE_KEY);
  }

  const value = useMemo<AuthContextValue>(
    () => ({
      session,
      isLoading,
      isAuthenticated: Boolean(session),
      isAdmin: session?.role === "admin",
      login,
      logout
    }),
    [isLoading, session]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return context;
}
