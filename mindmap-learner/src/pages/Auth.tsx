import { useState } from "react";
import { motion } from "framer-motion";
import { Sparkles, Eye, EyeOff } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useNavigate } from "react-router-dom";
import { useToast } from "@/hooks/use-toast";
import { extractErrorMessage } from "@/lib/utils";

export default function AuthPage() {
  const [isLogin, setIsLogin] = useState(true);
  const [showPassword, setShowPassword] = useState(false);
  const [form, setForm] = useState({ username: "", email: "", password: "" });
  const navigate = useNavigate();
  const { toast } = useToast();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.username || !form.password || (!isLogin && !form.email)) {
      toast({ title: "Please fill in all fields", variant: "destructive" });
      return;
    }

    if (!isLogin) {
      // Keep signup local until a backend endpoint is available.
      localStorage.setItem(
        "user",
        JSON.stringify({ username: form.username, email: form.email })
      );
      toast({ title: "Sign up successful" });
      navigate("/");
      return;
    }

    const backendUrl = (import.meta.env.VITE_BACKEND_URL as string | undefined)?.trim();
    if (!backendUrl) {
      toast({ title: "Backend URL is not configured", variant: "destructive" });
      return;
    }

    try {
      const response = await fetch(`${backendUrl.replace(/\/$/, "")}/api/v1/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: form.username, password: form.password }),
      });

      const data = await response.json().catch(() => null);

      if (!response.ok) {
        const message = extractErrorMessage(data, "Login failed");
        toast({ title: message, variant: "destructive" });
        return;
      }

      const token = data?.access_token;
      if (!token) {
        toast({ title: "Login failed: access_token missing", variant: "destructive" });
        return;
      }

      localStorage.setItem("authToken", token);
      localStorage.setItem(
        "authTokenType",
        data?.token_type || "bearer"
      );
      localStorage.setItem("user", JSON.stringify(data?.user));
      toast({ title: "Login successful" });
      navigate("/");
    } catch (error) {
      toast({ title: "Unable to reach server", variant: "destructive" });
    }
  };

  return (
    <div className="min-h-screen bg-background flex items-center justify-center px-4">
      <motion.div
        initial={{ opacity: 0, y: 30 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full max-w-sm"
      >
        <div className="flex items-center justify-center gap-2 mb-8">
          <Sparkles className="h-7 w-7 text-primary" />
          <span className="text-xl font-bold tracking-tight text-foreground">eat the shack</span>
        </div>

        <div className="rounded-xl border border-border bg-card p-6">
          <h2 className="text-xl font-bold text-foreground mb-1">
            {isLogin ? "Login" : "Sign up"}
          </h2>
          <p className="text-sm text-muted-foreground mb-6">
            {isLogin ? "Welcome back!" : "Create your account"}
          </p>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="username">Username</Label>
              <Input
                id="username"
                placeholder="Enter username"
                value={form.username}
                onChange={(e) => setForm({ ...form, username: e.target.value })}
              />
            </div>

            {!isLogin && (
              <motion.div
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: "auto" }}
                exit={{ opacity: 0, height: 0 }}
                className="space-y-2"
              >
                <Label htmlFor="email">Email</Label>
                <Input
                  id="email"
                  type="email"
                  placeholder="Enter Email"
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                />
              </motion.div>
            )}

            <div className="space-y-2">
              <Label htmlFor="password">Password</Label>
              <div className="relative">
                <Input
                  id="password"
                  type={showPassword ? "text" : "password"}
                  placeholder="Enter Password"
                  value={form.password}
                  onChange={(e) => setForm({ ...form, password: e.target.value })}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                >
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>

            <Button type="submit" variant="hero" className="w-full">
              {isLogin ? "Login" : "Sign up"}
            </Button>
          </form>

          <p className="mt-4 text-center text-sm text-muted-foreground">
            {isLogin ? "Don't have an account?" : "Already have an account?"}
            <button
              onClick={() => setIsLogin(!isLogin)}
              className="ml-1 font-medium text-primary hover:underline"
            >
              {isLogin ? "Sign up" : "Login"}
            </button>
          </p>
        </div>
      </motion.div>
    </div>
  );
}
