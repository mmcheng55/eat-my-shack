import { motion } from "framer-motion";
import { Plus, BookOpen, Brain, Award, TrendingUp, ExternalLink, Flame, Clock, Trophy, Target, Zap, Star } from "lucide-react";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useToast } from "@/hooks/use-toast";
import { useNavigate } from "react-router-dom";
import { extractErrorMessage } from "@/lib/utils";
import studyA from "@/assets/study-a.jpg";
import studyB from "@/assets/study-b.jpg";
import studyC from "@/assets/study-c.jpg";
import studyD from "@/assets/study-d.jpg";
import logo from "@/assets/logo.png";
import AppNavbar from "@/components/AppNavbar";

const heroImages = [studyA, studyB, studyC, studyD];

const savedQualifications = [
	{ name: "AWS Certified Machine Learning – Specialty", provider: "Amazon Web Services", match: 92, course: "Machine Learning Fundamentals", url: "https://aws.amazon.com/certification/certified-machine-learning-specialty/" },
	{ name: "TensorFlow Developer Certificate", provider: "Google", match: 87, course: "Machine Learning Fundamentals", url: "https://www.tensorflow.org/certificate" },
];

const achievements = [
	{ icon: Flame, label: "First Upload", unlocked: true },
	{ icon: Brain, label: "Mindmap Master", unlocked: true },
	{ icon: Star, label: "Quiz Ace", unlocked: true },
	{ icon: Trophy, label: "Course Complete", unlocked: false },
	{ icon: Zap, label: "Speed Learner", unlocked: false },
];

type CourseSchema = {
	course_id: string;
	course_title?: string | null;
	mindmap_url?: string | null;
	owner_id?: number | null;
	created_at?: string | null;
};

const formatCourseDate = (value?: string | null) => {
	if (!value) return "Unknown date";
	const parsed = new Date(value);
	return Number.isNaN(parsed.valueOf()) ? value : parsed.toLocaleDateString();
};

export default function IndexPage() {
	const navigate = useNavigate();
	const { toast } = useToast();
	const [isCreateOpen, setIsCreateOpen] = useState(false);
	const [isSubmitting, setIsSubmitting] = useState(false);
	const [createForm, setCreateForm] = useState({ courseTitle: "" });
	const [courses, setCourses] = useState<CourseSchema[]>([]);
	const [isLoadingCourses, setIsLoadingCourses] = useState(false);
	const [coursesError, setCoursesError] = useState<string | null>(null);

	const clearAuthAndRedirect = () => {
		localStorage.removeItem("authToken");
		localStorage.removeItem("authTokenType");
		localStorage.removeItem("user");
		navigate("/login", { replace: true });
	};

	const scrollToCourses = () => {
		document.getElementById("my-courses")?.scrollIntoView({ behavior: "smooth" });
	};

	const handleCreateCourse = async (event: React.FormEvent) => {
		event.preventDefault();
		if (isSubmitting) return;

		const backendUrl = (import.meta.env.VITE_BACKEND_URL as string | undefined)?.trim();
		if (!backendUrl) {
			toast({ title: "Backend URL is not configured", variant: "destructive" });
			return;
		}

		const payload = {
			course_title: createForm.courseTitle.trim() || null,
		};

		const token = localStorage.getItem("authToken");
		const tokenType = localStorage.getItem("authTokenType") || "bearer";
		const headers: Record<string, string> = { "Content-Type": "application/json" };
		if (token) {
			headers.Authorization = `${tokenType} ${token}`;
		}

		try {
			setIsSubmitting(true);
			const response = await fetch(`${backendUrl.replace(/\/$/, "")}/api/v1/course`, {
				method: "POST",
				headers,
				body: JSON.stringify(payload),
			});

			if (response.status === 401) {
				clearAuthAndRedirect();
				return;
			}

			const data = await response.json().catch(() => null);

			if (!response.ok) {
				const message = extractErrorMessage(data, "Unable to create course");
				toast({ title: message, variant: "destructive" });
				return;
			}

			toast({ title: "Course created" });
			setIsCreateOpen(false);
			window.location.reload();
		} catch (error) {
			toast({ title: "Unable to reach server", variant: "destructive" });
		} finally {
			setIsSubmitting(false);
		}
	};

	useEffect(() => {
		const backendUrl = (import.meta.env.VITE_BACKEND_URL as string | undefined)?.trim();
		if (!backendUrl) {
			setCoursesError("Backend URL is not configured");
			return;
		}

		const token = localStorage.getItem("authToken");
		if (!token) {
			setCoursesError("Access token is missing");
			toast({ title: "Access token is missing", variant: "destructive" });
			return;
		}

		const controller = new AbortController();
		const loadCourses = async () => {
			setIsLoadingCourses(true);
			setCoursesError(null);
			try {
				const response = await fetch(`${backendUrl.replace(/\/$/, "")}/api/v1/courses`, {
					method: "GET",
					headers: { Authorization: `Bearer ${token}` },
					signal: controller.signal,
				});

				if (response.status === 401) {
					clearAuthAndRedirect();
					return;
				}

				const data = await response.json().catch(() => null);
				if (!response.ok) {
					const message = extractErrorMessage(data, "Unable to load courses");
					setCoursesError(message);
					toast({ title: message, variant: "destructive" });
					return;
				}

				const list = Array.isArray(data) ? data : Array.isArray(data?.data) ? data.data : null;
				if (!list) {
					setCoursesError("Unexpected response when loading courses");
					toast({ title: "Unexpected response when loading courses", variant: "destructive" });
					return;
				}

				setCourses(list);
			} catch (error) {
				if ((error as Error)?.name !== "AbortError") {
					setCoursesError("Unable to reach server");
					toast({ title: "Unable to reach server", variant: "destructive" });
				}
			} finally {
				setIsLoadingCourses(false);
			}
		};

		loadCourses();
		return () => controller.abort();
	}, [navigate, toast]);

	return (
		<div className="min-h-screen bg-background">
			{/* ── Nav ── */}
			<AppNavbar
				className="sticky top-0 z-50 flex items-center justify-between border-b border-border bg-background/80 backdrop-blur-md px-6 py-4 lg:px-12"
				left={
					<motion.div initial={{ opacity: 0, x: -20 }} animate={{ opacity: 1, x: 0 }} className="flex items-center gap-2">
						<img src={logo} alt="eat the shack" className="h-9 w-9 rounded-lg" />
						<span className="text-xl font-bold tracking-tight text-foreground">eat the shack</span>
					</motion.div>
				}
				rightActions={
					<motion.div initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }}>
						<Button variant="hero-outline" size="sm" onClick={scrollToCourses}>
							My Courses
						</Button>
					</motion.div>
				}
			/>

			{/* ── Hero: Photo + Stats ── */}
			<section className="mx-auto max-w-5xl px-6 py-10 lg:py-14">
				{/* Photos strip */}
				<div className="grid grid-cols-4 gap-3 mb-8">
					{heroImages.map((img, i) => (
						<motion.div
							key={i}
							initial={{ opacity: 0, y: 20 }}
							animate={{ opacity: 1, y: 0 }}
							transition={{ delay: i * 0.1 }}
							className="overflow-hidden rounded-xl h-48"
						>
							<img
								src={img}
								alt={`Study scene ${i + 1}`}
								className="h-full w-full object-cover"
							/>
						</motion.div>
					))}
				</div>

				{/* Stats row */}
				<div className="grid grid-cols-2 gap-4 lg:grid-cols-4 mb-8">
					{[
						{ icon: Flame, value: "12", label: "Day Streak", color: "text-orange-500" },
						{ icon: Clock, value: "47h", label: "Total Study Time", color: "text-primary" },
						{ icon: BookOpen, value: "1", label: "Course Active", color: "text-primary" },
						{ icon: Target, value: "68%", label: "Goal Progress", color: "text-primary" },
					].map((stat, i) => (
						<motion.div
							key={stat.label}
							initial={{ opacity: 0, y: 15 }}
							animate={{ opacity: 1, y: 0 }}
							transition={{ delay: 0.15 + i * 0.05 }}
							className="rounded-xl border border-border bg-card p-4"
						>
							<stat.icon className={`h-5 w-5 mb-2 ${stat.color}`} />
							<p className="text-2xl font-bold text-foreground">{stat.value}</p>
							<p className="text-xs text-muted-foreground">{stat.label}</p>
						</motion.div>
					))}
				</div>

				{/* Goal progress */}
				<motion.div
					initial={{ opacity: 0, y: 15 }}
					animate={{ opacity: 1, y: 0 }}
					transition={{ delay: 0.4 }}
					className="rounded-xl border border-border bg-card p-5 mb-8"
				>
					<div className="flex items-center justify-between mb-3">
						<div className="flex items-center gap-2">
							<Target className="h-4 w-4 text-primary" />
							<span className="text-sm font-semibold text-foreground">Weekly Goal: Complete 3 study sessions</span>
						</div>
						<span className="text-sm font-bold text-primary">2 / 3</span>
					</div>
					<div className="h-3 rounded-full bg-muted overflow-hidden">
						<motion.div
							className="h-full rounded-full bg-primary"
							initial={{ width: 0 }}
							animate={{ width: "66%" }}
							transition={{ delay: 0.6, duration: 0.8, ease: "easeOut" }}
						/>
					</div>
					<p className="text-xs text-muted-foreground mt-2">1 more session to hit your goal this week! 💪</p>
				</motion.div>

				{/* Achievements */}
				<motion.div initial={{ opacity: 0, y: 15 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.5 }}>
					<p className="text-sm font-semibold text-foreground mb-3">Achievements</p>
					<div className="flex gap-3 overflow-x-auto pb-2">
						{achievements.map((badge, i) => (
							<motion.div
								key={badge.label}
								initial={{ opacity: 0, scale: 0.8 }}
								animate={{ opacity: 1, scale: 1 }}
								transition={{ delay: 0.55 + i * 0.05 }}
								className={`flex flex-col items-center gap-1.5 rounded-xl border p-3 min-w-[80px] transition-colors ${
									badge.unlocked ? "border-primary/30 bg-primary/5" : "border-border bg-card opacity-40"
								}`}
							>
								<badge.icon className={`h-6 w-6 ${badge.unlocked ? "text-primary" : "text-muted-foreground"}`} />
								<span className="text-[10px] font-medium text-muted-foreground text-center leading-tight">{badge.label}</span>
							</motion.div>
						))}
					</div>
				</motion.div>
			</section>

			{/* ── My Courses Section ── */}
			<section id="my-courses" className="px-6 py-16 lg:py-24">
				<div className="mx-auto max-w-4xl">
					<motion.div
						initial={{ opacity: 0, y: 20 }}
						whileInView={{ opacity: 1, y: 0 }}
						viewport={{ once: true }}
						transition={{ duration: 0.5 }}
						className="flex items-center justify-between mb-10"
					>
						<h2 className="text-3xl font-bold text-foreground">My Courses</h2>
						<Button variant="hero" size="sm" onClick={() => setIsCreateOpen(true)}>
							<Plus className="mr-1 h-4 w-4" />
							New Course
						</Button>
					</motion.div>

					<Dialog open={isCreateOpen} onOpenChange={setIsCreateOpen}>
						<DialogContent>
							<DialogHeader>
								<DialogTitle>Create a new course</DialogTitle>
								<DialogDescription>Provide the base details for your new course.</DialogDescription>
							</DialogHeader>
							<form onSubmit={handleCreateCourse} className="space-y-4">
								<div className="space-y-2">
									<Label htmlFor="courseTitle">Course title</Label>
									<Input
										id="courseTitle"
										placeholder="e.g. Machine Learning Fundamentals"
										value={createForm.courseTitle}
										onChange={(e) => setCreateForm({ ...createForm, courseTitle: e.target.value })}
									/>
								</div>
								<DialogFooter>
									<Button type="button" variant="ghost" onClick={() => setIsCreateOpen(false)}>
										Cancel
									</Button>
									<Button type="submit" variant="hero" disabled={isSubmitting}>
										{isSubmitting ? "Creating..." : "Create course"}
									</Button>
								</DialogFooter>
							</form>
						</DialogContent>
					</Dialog>

					{isLoadingCourses ? (
						<div className="text-center py-20">
							<BookOpen className="mx-auto mb-4 h-12 w-12 text-muted-foreground" />
							<p className="text-muted-foreground">Loading courses...</p>
						</div>
					) : courses.length === 0 ? (
						<div className="text-center py-20">
							<BookOpen className="mx-auto mb-4 h-12 w-12 text-muted-foreground" />
							<p className="text-muted-foreground">
								{coursesError || "No courses yet. Create your first one!"}
							</p>
						</div>
					) : (
						<div className="grid gap-4">
							{courses.map((course, i) => (
								<motion.button
									key={course.course_id}
									initial={{ opacity: 0, y: 15 }}
									whileInView={{ opacity: 1, y: 0 }}
									viewport={{ once: true }}
									transition={{ delay: i * 0.05 }}
									onClick={() => navigate(`/course/${course.course_id}`)}
									className="flex items-center gap-4 rounded-xl border border-border bg-card p-5 text-left transition-all duration-200 hover:border-primary/40 hover:shadow-[var(--shadow-glow)]"
								>
									<div className="flex h-12 w-12 items-center justify-center rounded-lg bg-primary/10">
										<Brain className="h-6 w-6 text-primary" />
									</div>
									<div className="flex-1">
										<h3 className="font-semibold text-foreground">{course.course_title || "Untitled course"}</h3>
										<p className="text-sm text-muted-foreground">
											Owner {course.owner_id ?? "Unknown"} · Created {formatCourseDate(course.created_at)}
										</p>
									</div>
								</motion.button>
							))}
						</div>
					)}

					<motion.button
						initial={{ opacity: 0, y: 15 }}
						whileInView={{ opacity: 1, y: 0 }}
						viewport={{ once: true }}
						transition={{ delay: 0.1 }}
						onClick={() => setIsCreateOpen(true)}
						className="mt-4 flex w-full items-center justify-center gap-2 rounded-xl border-2 border-dashed border-border p-5 text-muted-foreground transition-all duration-200 hover:border-primary/40 hover:text-primary"
					>
						<Plus className="h-5 w-5" />
						<span className="font-medium">Create a new course</span>
					</motion.button>
				</div>
			</section>
		</div>
	);
}
