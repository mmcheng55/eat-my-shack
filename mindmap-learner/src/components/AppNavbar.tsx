import { User } from "lucide-react";
import { Link } from "react-router-dom";
import type { ReactNode } from "react";

interface AppNavbarProps {
  className?: string;
  left: ReactNode;
  rightActions?: ReactNode;
}

function getStoredUserName(): string {
  try {
    const stored = localStorage.getItem("user");
    if (!stored) return "Guest";
    const parsed = JSON.parse(stored);
    return parsed?.username || parsed?.email || "Guest";
  } catch {
    return "Guest";
  }
}

export default function AppNavbar({ className, left, rightActions }: AppNavbarProps) {
  const userName = getStoredUserName();

  return (
    <nav className={className}>
      <div className="flex items-center gap-4">{left}</div>
      <div className="flex items-center gap-4">
        <Link
          to="/logout"
          className="inline-flex items-center gap-2 text-sm font-semibold text-foreground hover:opacity-80"
          aria-label="Log out"
        >
          <User className="h-4 w-4" />
          <span>{userName}</span>
        </Link>
        {rightActions}
      </div>
    </nav>
  );
}
