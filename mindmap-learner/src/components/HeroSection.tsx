import { motion } from "framer-motion";
import { BookOpen, Brain, Mic, FileText, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useNavigate } from "react-router-dom";
import AppNavbar from "@/components/AppNavbar";

const features = [
	{
		icon: FileText,
		title: "Upload & Extract",
		description:
			"Upload PDFs, lecture slides, and notes. AI extracts key concepts automatically.",
	},
	{
		icon: Brain,
		title: "Smart Mindmaps",
		description: "Generate dynamic mindmaps from your materials. See how concepts connect.",
	},
	{
		icon: BookOpen,
		title: "AI Notes",
		description: "Generate comprehensive study notes from your mindmap structure.",
	},
	{
		icon: Mic,
		title: "Quiz & Podcasts",
		description: "Test yourself with AI quizzes and listen to generated study podcasts.",
	},
];

export default function HeroSection() {
	const navigate = useNavigate();

	return (
		<div className="relative min-h-screen overflow-hidden bg-gradient-hero">
			{/* Background decoration */}
			<div className="absolute inset-0 overflow-hidden">
				<div className="absolute -top-40 -right-40 h-80 w-80 rounded-full bg-teal/20 blur-3xl animate-float" />
				<div className="absolute top-1/2 -left-20 h-60 w-60 rounded-full bg-lime/10 blur-3xl animate-float" style={{ animationDelay: "2s" }} />
				<div className="absolute bottom-20 right-1/4 h-40 w-40 rounded-full bg-sage/10 blur-3xl animate-float" style={{ animationDelay: "4s" }} />
			</div>

			{/* Nav */}
			<AppNavbar
				className="relative z-10 flex items-center justify-between px-6 py-5 lg:px-12"
				left={
					<motion.div
						initial={{ opacity: 0, x: -20 }}
						animate={{ opacity: 1, x: 0 }}
						className="flex items-center gap-2"
					>
						<Sparkles className="h-7 w-7 text-primary" />
						<span className="text-xl font-bold tracking-tight text-foreground">
							eat the shack
						</span>
					</motion.div>
				}
				rightActions={
					<motion.div initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }}>
						<Button variant="hero-outline" size="sm" onClick={() => navigate("/dashboard")}>
							My Courses
						</Button>
					</motion.div>
				}
			/>

			{/* Hero */}
			<div className="relative z-10 mx-auto max-w-6xl px-6 pt-20 pb-32 lg:pt-32">
				<motion.div
					initial={{ opacity: 0, y: 30 }}
					animate={{ opacity: 1, y: 0 }}
					transition={{ duration: 0.7, ease: "easeOut" }}
					className="text-center"
				>
					<h1 className="text-5xl font-bold leading-tight tracking-tight text-foreground sm:text-6xl lg:text-7xl">
						Learn smarter,
						<br />
						<span className="text-gradient-lime">not harder.</span>
					</h1>
					<p className="mx-auto mt-6 max-w-2xl text-lg text-muted-foreground">
						Upload your study materials and let AI build mindmaps, generate notes,
						create quizzes, and produce podcasts — all from your own content.
					</p>
					<div className="mt-10 flex flex-col items-center gap-4 sm:flex-row sm:justify-center">
						<Button variant="hero" size="xl" onClick={() => navigate("/course/new")}>
							Create a Course
						</Button>
						<Button variant="hero-outline" size="lg" onClick={() => navigate("/dashboard")}>
							Browse Courses
						</Button>
					</div>
				</motion.div>

				{/* Feature cards */}
				<div className="mt-24 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
					{features.map((feature, i) => (
						<motion.div
							key={feature.title}
							initial={{ opacity: 0, y: 30 }}
							animate={{ opacity: 1, y: 0 }}
							transition={{ duration: 0.5, delay: 0.3 + i * 0.1 }}
							className="group rounded-xl border border-border bg-card/60 p-6 backdrop-blur-sm transition-all duration-300 hover:border-primary/40 hover:shadow-[var(--shadow-glow)]"
						>
							<feature.icon className="mb-4 h-8 w-8 text-primary transition-transform duration-300 group-hover:scale-110" />
							<h3 className="mb-2 text-base font-semibold text-foreground">{feature.title}</h3>
							<p className="text-sm text-muted-foreground">{feature.description}</p>
						</motion.div>
					))}
				</div>
			</div>
		</div>
	);
}
