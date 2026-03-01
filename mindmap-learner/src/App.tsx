import { Toaster } from "@/components/ui/toaster";
import { Toaster as Sonner } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Routes, Route, useLocation, useNavigate } from "react-router-dom";
import { useEffect } from "react";
import Index from "./pages/Index";
import Auth from "./pages/Auth";
import NewCourse from "./pages/NewCourse";
import CourseView from "./pages/CourseView";
import Logout from "./pages/Logout";
import NotFound from "./pages/NotFound";

const queryClient = new QueryClient();

const decodeJwtPayload = (token: string) => {
  const parts = token.split(".");
  if (parts.length !== 3) return null;
  try {
    const normalized = parts[1].replace(/-/g, "+").replace(/_/g, "/");
    const padded = normalized.padEnd(Math.ceil(normalized.length / 4) * 4, "=");
    const payload = JSON.parse(atob(padded));
    return payload && typeof payload === "object" ? payload : null;
  } catch {
    return null;
  }
};

const isTokenExpiredOrInvalid = (token: string) => {
  const payload = decodeJwtPayload(token);
  if (!payload) {
    return token.split(".").length === 3;
  }
  if (typeof payload.exp !== "number") {
    return false;
  }
  return payload.exp * 1000 <= Date.now();
};

const AuthTokenGuard = () => {
  const location = useLocation();
  const navigate = useNavigate();

  useEffect(() => {
    if (!location.pathname.startsWith("/auth")) {
      return;
    }

    const token = localStorage.getItem("authToken");
    if (!token) return;

    if (isTokenExpiredOrInvalid(token)) {
      localStorage.removeItem("authToken");
      localStorage.removeItem("authTokenType");
      localStorage.removeItem("user");
      navigate("/login", { replace: true });
    }
  }, [location.pathname, navigate]);

  return null;
};

const App = () => (
  <QueryClientProvider client={queryClient}>
    <TooltipProvider>
      <Toaster />
      <Sonner />
      <BrowserRouter>
        <AuthTokenGuard />
        <Routes>
          <Route path="/" element={<Index />} />
          <Route path="/auth" element={<Auth />} />
          <Route path="/login" element={<Auth />} />
          <Route path="/logout" element={<Logout />} />
          <Route path="/course/new" element={<NewCourse />} />
          <Route path="/course/:id" element={<CourseView />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </BrowserRouter>
    </TooltipProvider>
  </QueryClientProvider>
);

export default App;
