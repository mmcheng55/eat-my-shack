import { motion } from "framer-motion";
import { ArrowLeft, Plus, BookOpen } from "lucide-react";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { useToast } from "@/hooks/use-toast";
import { useNavigate } from "react-router-dom";
import AppNavbar from "@/components/AppNavbar";
import { extractErrorMessage } from "@/lib/utils";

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

export default function DashboardPage() {
	const navigate = useNavigate();
	const { toast } = useToast();
	const [courses, setCourses] = useState<CourseSchema[]>([]);
	const [isLoadingCourses, setIsLoadingCourses] = useState(false);
	const [coursesError, setCoursesError] = useState<string | null>(null);

	const clearAuthAndRedirect = () => {
		localStorage.removeItem("authToken");
		localStorage.removeItem("authTokenType");
		localStorage.removeItem("user");
		navigate("/login", { replace: true });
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
			<AppNavbar
				className="flex items-center justify-between border-b border-border px-6 py-4"
				left={
					<>
						<Button variant="ghost" size="icon" onClick={() => navigate("/")}>
							<ArrowLeft className="h-5 w-5" />
						</Button>
						<h1 className="text-lg font-semibold text-foreground">My Courses</h1>
					</>
				}
				rightActions={
					<Button variant="hero" size="sm" onClick={() => navigate("/course/new")}>
						<Plus className="mr-1 h-4 w-4" />
						New Course
					</Button>
				}
			/>

			<div className="mx-auto max-w-4xl px-6 py-10">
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
								animate={{ opacity: 1, y: 0 }}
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
			</div>
		</div>
	);
}

function Brain(props: React.SVGProps<SVGSVGElement>) {
	return (
		<svg
			xmlns="http://www.w3.org/2000/svg"
			viewBox="0 0 24 24"
			fill="none"
			stroke="currentColor"
			strokeWidth="2"
			strokeLinecap="round"
			strokeLinejoin="round"
			{...props}
		>
			<path d="M12 5a3 3 0 1 0-5.997.125 4 4 0 0 0-2.526 5.77 4 4 0 0 0 .556 6.588A4 4 0 1 0 12 18Z" />
			<path d="M12 5a3 3 0 1 1 5.997.125 4 4 0 0 1 2.526 5.77 4 4 0 0 1-.556 6.588A4 4 0 1 1 12 18Z" />
			<path d="M15 13a4.5 4.5 0 0 1-3-4 4.5 4.5 0 0 1-3 4" />
			<path d="M17.599 6.5a3 3 0 0 0 .399-1.375" />
			<path d="M6.003 5.125A3 3 0 0 0 6.401 6.5" />
			<path d="M3.477 10.896a4 4 0 0 1 .585-.396" />
			<path d="M19.938 10.5a4 4 0 0 1 .585.396" />
			<path d="M6 18a4 4 0 0 1-1.967-.516" />
			<path d="M19.967 17.484A4 4 0 0 1 18 18" />
		</svg>
	);
}
