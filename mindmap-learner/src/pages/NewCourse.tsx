import { useState } from "react";
import { motion } from "framer-motion";
import { ArrowLeft, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useNavigate } from "react-router-dom";
import { Input } from "@/components/ui/input";
import AppNavbar from "@/components/AppNavbar";

export default function NewCoursePage() {
  const navigate = useNavigate();
  const [courseName, setCourseName] = useState("");
  const [isCreating, setIsCreating] = useState(false);

  const handleCreate = () => {
    if (!courseName.trim()) return;
    setIsCreating(true);
    setTimeout(() => {
      navigate("/course/demo");
    }, 500);
  };

  return (
    <div className="min-h-screen bg-background">
      <AppNavbar
        className="flex items-center justify-between border-b border-border px-6 py-4"
        left={
          <>
            <Button variant="ghost" size="icon" onClick={() => navigate("/")}>
              <ArrowLeft className="h-5 w-5" />
            </Button>
            <h1 className="text-lg font-semibold text-foreground">Create New Course</h1>
          </>
        }
      />

      <div className="mx-auto max-w-lg px-6 py-20">
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="space-y-6 text-center">
          <h2 className="text-3xl font-bold text-foreground">Name your course</h2>
          <p className="text-muted-foreground">You'll upload materials and build your mindmap in the next step.</p>
          <Input
            placeholder="e.g. Machine Learning Fundamentals"
            value={courseName}
            onChange={(e) => setCourseName(e.target.value)}
            className="h-14 text-center text-lg border-border bg-card text-foreground placeholder:text-muted-foreground focus:ring-primary"
            onKeyDown={(e) => e.key === "Enter" && handleCreate()}
          />
          <Button variant="hero" size="xl" className="w-full" onClick={handleCreate} disabled={!courseName.trim() || isCreating}>
            {isCreating ? <Loader2 className="h-5 w-5 animate-spin" /> : "Create & Start"}
          </Button>
        </motion.div>
      </div>
    </div>
  );
}
