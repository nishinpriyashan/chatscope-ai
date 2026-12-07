import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import axios from "axios";
import { z } from "zod";
import { Lock, Mail, User } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

const loginSchema = z.object({
  email: z.string().email("Please enter a valid email address."),
  password: z.string().min(8, "Password must be at least 8 characters."),
});

const registerSchema = loginSchema.extend({
  username: z
    .string()
    .min(3, "Username must be at least 3 characters.")
    .regex(/^[a-zA-Z0-9_-]+$/, "Letters, numbers, underscores, or hyphens only."),
});

type LoginValues = z.infer<typeof loginSchema>;
type RegisterValues = z.infer<typeof registerSchema>;

export function AuthPage() {
  const navigate = useNavigate();
  const { user, login, register, logout } = useAuth();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const loginForm = useForm<LoginValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: "", password: "" },
  });

  const registerForm = useForm<RegisterValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: { username: "", email: "", password: "" },
  });

  const extractError = (err: unknown): string => {
    if (axios.isAxiosError(err)) {
      return (
        (err.response?.data as { error?: { message?: string } } | undefined)?.error
          ?.message || err.message
      );
    }
    return "Authentication request failed.";
  };

  const onLoginSubmit = async (values: LoginValues) => {
    setSubmitting(true);
    setErrorMsg(null);
    try {
      await login(values.email, values.password);
      navigate("/dashboard");
    } catch (err) {
      setErrorMsg(extractError(err));
    } finally {
      setSubmitting(false);
    }
  };

  const onRegisterSubmit = async (values: RegisterValues) => {
    setSubmitting(true);
    setErrorMsg(null);
    try {
      await register(values.username, values.email, values.password);
      navigate("/dashboard");
    } catch (err) {
      setErrorMsg(extractError(err));
    } finally {
      setSubmitting(false);
    }
  };

  if (user) {
    return (
      <div className="max-w-md mx-auto py-8">
        <Card>
          <CardHeader>
            <CardTitle>Signed in as @{user.username}</CardTitle>
            <CardDescription>{user.email}</CardDescription>
          </CardHeader>
          <CardContent className="flex gap-3">
            <Button onClick={() => navigate("/dashboard")}>Go to Dashboard</Button>
            <Button variant="secondary" onClick={logout}>
              Sign Out
            </Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="max-w-md mx-auto py-8">
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle className="text-xl">
              {mode === "login" ? "Sign in to ChatScope AI" : "Create your account"}
            </CardTitle>
            <Badge variant="success">JWT Secured</Badge>
          </div>
          <CardDescription>
            User-isolated workspaces with bcrypt hashing and JWT authentication.
          </CardDescription>
        </CardHeader>

        <CardContent className="space-y-5">
          <div className="grid grid-cols-2 gap-2 p-1 rounded-xl bg-[#080D1B] border border-slate-800">
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setErrorMsg(null);
              }}
              className={`py-2 text-xs font-semibold rounded-lg transition-colors ${
                mode === "login"
                  ? "bg-[#7C5CFC] text-white"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => {
                setMode("register");
                setErrorMsg(null);
              }}
              className={`py-2 text-xs font-semibold rounded-lg transition-colors ${
                mode === "register"
                  ? "bg-[#7C5CFC] text-white"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              Register
            </button>
          </div>

          {mode === "login" ? (
            <form onSubmit={loginForm.handleSubmit(onLoginSubmit)} className="space-y-4">
              <div className="space-y-1.5">
                <label className="text-xs font-medium text-slate-300 flex items-center gap-1.5">
                  <Mail className="h-3.5 w-3.5 text-slate-400" />
                  Email
                </label>
                <input
                  type="email"
                  {...loginForm.register("email")}
                  placeholder="you@example.com"
                  className="w-full rounded-xl bg-[#080D1B] border border-slate-700/70 px-3.5 py-2.5 text-sm text-white placeholder:text-slate-500 focus:outline-none focus:ring-2 focus:ring-[#7C5CFC]"
                />
                {loginForm.formState.errors.email && (
                  <p className="text-xs text-[#EF4444]">
                    {loginForm.formState.errors.email.message}
                  </p>
                )}
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-medium text-slate-300 flex items-center gap-1.5">
                  <Lock className="h-3.5 w-3.5 text-slate-400" />
                  Password
                </label>
                <input
                  type="password"
                  {...loginForm.register("password")}
                  placeholder="••••••••"
                  className="w-full rounded-xl bg-[#080D1B] border border-slate-700/70 px-3.5 py-2.5 text-sm text-white placeholder:text-slate-500 focus:outline-none focus:ring-2 focus:ring-[#7C5CFC]"
                />
                {loginForm.formState.errors.password && (
                  <p className="text-xs text-[#EF4444]">
                    {loginForm.formState.errors.password.message}
                  </p>
                )}
              </div>

              <Button type="submit" className="w-full" disabled={submitting}>
                {submitting ? "Signing in..." : "Sign In"}
              </Button>
            </form>
          ) : (
            <form onSubmit={registerForm.handleSubmit(onRegisterSubmit)} className="space-y-4">
              <div className="space-y-1.5">
                <label className="text-xs font-medium text-slate-300 flex items-center gap-1.5">
                  <User className="h-3.5 w-3.5 text-slate-400" />
                  Username
                </label>
                <input
                  type="text"
                  {...registerForm.register("username")}
                  placeholder="alex_carter"
                  className="w-full rounded-xl bg-[#080D1B] border border-slate-700/70 px-3.5 py-2.5 text-sm text-white placeholder:text-slate-500 focus:outline-none focus:ring-2 focus:ring-[#7C5CFC]"
                />
                {registerForm.formState.errors.username && (
                  <p className="text-xs text-[#EF4444]">
                    {registerForm.formState.errors.username.message}
                  </p>
                )}
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-medium text-slate-300 flex items-center gap-1.5">
                  <Mail className="h-3.5 w-3.5 text-slate-400" />
                  Email
                </label>
                <input
                  type="email"
                  {...registerForm.register("email")}
                  placeholder="you@example.com"
                  className="w-full rounded-xl bg-[#080D1B] border border-slate-700/70 px-3.5 py-2.5 text-sm text-white placeholder:text-slate-500 focus:outline-none focus:ring-2 focus:ring-[#7C5CFC]"
                />
                {registerForm.formState.errors.email && (
                  <p className="text-xs text-[#EF4444]">
                    {registerForm.formState.errors.email.message}
                  </p>
                )}
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-medium text-slate-300 flex items-center gap-1.5">
                  <Lock className="h-3.5 w-3.5 text-slate-400" />
                  Password
                </label>
                <input
                  type="password"
                  {...registerForm.register("password")}
                  placeholder="Minimum 8 characters"
                  className="w-full rounded-xl bg-[#080D1B] border border-slate-700/70 px-3.5 py-2.5 text-sm text-white placeholder:text-slate-500 focus:outline-none focus:ring-2 focus:ring-[#7C5CFC]"
                />
                {registerForm.formState.errors.password && (
                  <p className="text-xs text-[#EF4444]">
                    {registerForm.formState.errors.password.message}
                  </p>
                )}
              </div>

              <Button type="submit" className="w-full" disabled={submitting}>
                {submitting ? "Creating account..." : "Create Account"}
              </Button>
            </form>
          )}

          {errorMsg && (
            <div
              role="alert"
              className="rounded-xl border border-[#EF4444]/40 bg-[#EF4444]/10 p-3 text-xs text-[#FCA5A5]"
            >
              {errorMsg}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
