import { useState, useCallback, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  ArrowLeft,
  BookOpen,
  Brain,
  Mic,
  HelpCircle,
  ChevronRight,
  ChevronDown,
  Upload,
  FileText,
  Loader2,
  Plus,
  CheckCircle2,
  Sparkles,
  Award,
  ExternalLink,
  Calendar,
  MapPin,
  TrendingUp,
  AlertCircle,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { useToast } from "@/hooks/use-toast";
import { useNavigate, useParams } from "react-router-dom";
import { useDropzone } from "react-dropzone";
import ReactMarkdown from "react-markdown";
import AppNavbar from "@/components/AppNavbar";
import { extractErrorMessage } from "@/lib/utils";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Checkbox } from "@/components/ui/checkbox";
import { Label } from "@/components/ui/label";
import { Slider } from "@/components/ui/slider";
import MindmapViewer from "@/components/MindmapViewer";
import { DEMO_NEO4J_MINDMAP_COMPATIBLE } from "@/data/demoMindmapData";

// ── Demo data ──
const DEMO_MARKDOWN = `# Machine Learning Fundamentals

## 1. Supervised Learning
### 1.1 Regression
- Linear Regression
- Polynomial Regression
- Ridge & Lasso

### 1.2 Classification
- Logistic Regression
- Decision Trees
- Random Forests
- Support Vector Machines

## 2. Unsupervised Learning
### 2.1 Clustering
- K-Means
- DBSCAN
- Hierarchical Clustering

### 2.2 Dimensionality Reduction
- PCA
- t-SNE
- UMAP

## 3. Neural Networks
### 3.1 Fundamentals
- Perceptrons
- Activation Functions
- Backpropagation

### 3.2 Architectures
- CNNs (Convolutional)
- RNNs (Recurrent)
- Transformers

## 4. Model Evaluation
- Cross-Validation
- Bias-Variance Tradeoff
- Precision & Recall
- ROC Curves
`;

const DEMO_QUALIFICATIONS = [
  {
    name: "AWS Certified Machine Learning – Specialty",
    provider: "Amazon Web Services",
    match: 92,
    description: "Validates expertise in building, training, tuning, and deploying ML models on AWS.",
    topics: ["Supervised Learning", "Neural Networks", "Model Evaluation"],
    nextDate: "Rolling",
    format: "Online proctored",
    url: "https://aws.amazon.com/certification/certified-machine-learning-specialty/",
  },
  {
    name: "TensorFlow Developer Certificate",
    provider: "Google",
    match: 87,
    description: "Demonstrates proficiency in using TensorFlow to solve deep learning and ML problems.",
    topics: ["Neural Networks", "CNNs", "RNNs", "Transformers"],
    nextDate: "Rolling",
    format: "Online proctored",
    url: "https://www.tensorflow.org/certificate",
  },
  {
    name: "Microsoft Azure AI Engineer Associate",
    provider: "Microsoft",
    match: 78,
    description: "Validates skills in designing and implementing AI solutions on Azure.",
    topics: ["Supervised Learning", "Classification", "Model Evaluation"],
    nextDate: "Rolling",
    format: "Online / Test center",
    url: "https://learn.microsoft.com/en-us/certifications/azure-ai-engineer/",
  },
  {
    name: "IBM Data Science Professional Certificate",
    provider: "IBM (via Coursera)",
    match: 73,
    description: "Covers data science methodology, Python, SQL, machine learning, and data visualization.",
    topics: ["Regression", "Clustering", "PCA"],
    nextDate: "Self-paced",
    format: "Online",
    url: "https://www.coursera.org/professional-certificates/ibm-data-science",
  },
];

// ── Quiz configuration ──
const AVAILABLE_TOPICS = [
  "Supervised Learning",
  "Unsupervised Learning",
  "Neural Networks",
  "Model Evaluation",
  "Regression",
  "Classification",
  "Clustering",
  "Dimensionality Reduction",
  "CNNs",
  "RNNs",
  "Transformers",
];

const DIFFICULTY_OPTIONS = [
  { value: "easy", label: "Easy" },
  { value: "medium", label: "Medium" },
  { value: "hard", label: "Hard" },
] as const;

type Difficulty = "easy" | "medium" | "hard";

interface QuizConfig {
  topics: string[];
  num_questions: number;
  difficulty: Difficulty;
}

interface QuizQuestion {
  question: string;
  options: string[];
  answer: string;
  explanation: string;
}

interface QuizData {
  course_id: string;
  questions: QuizQuestion[];
}

type QuizState = "idle" | "loading" | "active" | "completed";

type Phase = "upload-refs" | "upload-lectures" | "mindmap" | "notes" | "wrong-questions" | "quiz" | "podcast" | "qualification";

const phases: { key: Phase; label: string; icon: React.ElementType; description: string }[] = [
  { key: "upload-refs", label: "Reference Books", icon: Upload, description: "Upload reference books to generate an overview mindmap" },
  { key: "upload-lectures", label: "Lecture Materials", icon: FileText, description: "Upload slides, notes, assignments & past papers to refine the mindmap" },
  { key: "mindmap", label: "Mindmap", icon: Brain, description: "View and explore your course mindmap" },
  { key: "notes", label: "Notes", icon: BookOpen, description: "Generate study notes from the mindmap" },
  { key: "wrong-questions", label: "Wrong Questions", icon: AlertCircle, description: "Upload wrong questions for analysis and improvement" },
  { key: "quiz", label: "Quiz", icon: HelpCircle, description: "Test yourself with AI-generated quizzes" },
  { key: "podcast", label: "Podcast", icon: Mic, description: "Generate audio study podcasts" },
];


// ── Upload panel component ──
function UploadPanel({
  title,
  description,
  files,
  onDrop,
  onRemove,
  onProcess,
  isProcessing,
  isComplete,
  buttonLabel,
}: {
  title: string;
  description: string;
  files: File[];
  onDrop: (f: File[]) => void;
  onRemove: (i: number) => void;
  onProcess: () => void;
  isProcessing: boolean;
  isComplete: boolean;
  buttonLabel: string;
}) {
  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "application/pdf": [".pdf"] },
    multiple: true,
  });

  if (isComplete) {
    return (
      <div className="flex flex-col items-center justify-center py-16 text-center">
        <CheckCircle2 className="h-16 w-16 text-primary mb-4" />
        <h3 className="text-xl font-semibold text-foreground mb-2">Done!</h3>
        <p className="text-muted-foreground">{title} have been processed successfully.</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h3 className="text-xl font-semibold text-foreground mb-2">{title}</h3>
        <p className="text-muted-foreground">{description}</p>
      </div>
      <div
        {...getRootProps()}
        className={`cursor-pointer rounded-xl border-2 border-dashed p-12 text-center transition-all duration-300 ${
          isDragActive ? "border-primary bg-primary/5" : "border-border hover:border-primary/40 hover:bg-card/60"
        }`}
      >
        <input {...getInputProps()} />
        <Upload className="mx-auto mb-4 h-10 w-10 text-muted-foreground" />
        <p className="text-foreground font-medium">{isDragActive ? "Drop files here" : "Drag & drop PDFs here"}</p>
        <p className="mt-1 text-sm text-muted-foreground">or click to browse</p>
      </div>

      {files.length > 0 && (
        <div className="space-y-2">
          <p className="text-sm font-medium text-muted-foreground">{files.length} file{files.length > 1 ? "s" : ""} selected</p>
          {files.map((file, i) => (
            <div key={i} className="flex items-center gap-3 rounded-lg border border-border bg-card p-3">
              <FileText className="h-5 w-5 text-primary" />
              <span className="flex-1 truncate text-sm text-foreground">{file.name}</span>
              <span className="text-xs text-muted-foreground">{(file.size / 1024 / 1024).toFixed(1)} MB</span>
              <button onClick={() => onRemove(i)} className="text-xs text-muted-foreground hover:text-destructive">Remove</button>
            </div>
          ))}
        </div>
      )}

      <Button variant="hero" size="xl" className="w-full" onClick={onProcess} disabled={files.length === 0 || isProcessing}>
        {isProcessing ? (
          <>
            <Loader2 className="h-5 w-5 animate-spin" />
            Processing...
          </>
        ) : (
          buttonLabel
        )}
      </Button>
    </div>
  );
}

// ── Course reference type ──
interface Course {
  course_id: string;
  course_name?: string;
  title?: string;
  name?: string;
  description?: string;
  user_id?: number;
  created_at?: string;
  updated_at?: string;
}

interface CourseReference {
  course_id: string;
  user_id: number;
  pdf_name: string;
  pdf_url?: string | null;
  material_type?: string | null;
}


// ── Main page ──
export default function CourseViewPage() {
  const navigate = useNavigate();
  const { id: courseId } = useParams();
  const { toast } = useToast();

  const [activePhase, setActivePhase] = useState<Phase>("upload-refs");

  // Course state
  const [courseTitle, setCourseTitle] = useState<string>("Loading...");
  const [isLoadingCourse, setIsLoadingCourse] = useState(false);

  // Upload refs state
  const [refFiles, setRefFiles] = useState<File[]>([]);
  const [refProcessing, setRefProcessing] = useState(false);
  const [refDone, setRefDone] = useState(false);

  // Upload lectures state
  const [lectureFiles, setLectureFiles] = useState<File[]>([]);
  const [lectureProcessing, setLectureProcessing] = useState(false);
  const [lectureDone, setLectureDone] = useState(false);

  // Wrong questions upload state
  const [wrongQuestionsFiles, setWrongQuestionsFiles] = useState<File[]>([]);
  const [wrongQuestionsProcessing, setWrongQuestionsProcessing] = useState(false);
  const [wrongQuestionsDone, setWrongQuestionsDone] = useState(false);

  // References state
  const [references, setReferences] = useState<CourseReference[]>([]);
  const [isLoadingReferences, setIsLoadingReferences] = useState(false);
  const [referencesError, setReferencesError] = useState<string | null>(null);

  // Quiz configuration state
  const [isQuizConfigOpen, setIsQuizConfigOpen] = useState(false);
  const [quizConfig, setQuizConfig] = useState<QuizConfig>({
    topics: [],
    num_questions: 10,
    difficulty: "medium",
  });
  const [isGeneratingQuiz, setIsGeneratingQuiz] = useState(false);

  // Quiz active state
  const [quizState, setQuizState] = useState<QuizState>("idle");
  const [quizData, setQuizData] = useState<QuizData | null>(null);
  const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0);
  const [userAnswers, setUserAnswers] = useState<Record<number, string>>({});
  const [showExplanation, setShowExplanation] = useState(false);

  // Fetch course details
  const loadCourse = useCallback(async () => {
    const backendUrl = (import.meta.env.VITE_BACKEND_URL as string | undefined)?.trim();
    if (!backendUrl) {
      setCourseTitle("Course Details");
      return;
    }

    if (!courseId) {
      setCourseTitle("Course Details");
      return;
    }

    const token = localStorage.getItem("authToken");
    if (!token) {
      setCourseTitle("Course Details");
      return;
    }

    setIsLoadingCourse(true);
    try {
      const url = new URL(`/api/v1/courses/${courseId}`, backendUrl).toString();
      const response = await fetch(url, {
        method: "GET",
        headers: { Authorization: `Bearer ${token}` },
      });

      if (!response.ok) {
        const data = await response.json().catch(() => null);
        const message = extractErrorMessage(data, "Unable to load course details");
        console.error(message);
        setCourseTitle("Course Details");
        return;
      }

      const courseData: Course = await response.json();
      setCourseTitle(courseData.course_name || courseData.title || courseData.name || "Course Details");
    } catch (error) {
      console.error("Error loading course:", error);
      setCourseTitle("Course Details");
    } finally {
      setIsLoadingCourse(false);
    }
  }, [courseId]);

  useEffect(() => {
    void loadCourse();
  }, [loadCourse]);

  const loadReferences = useCallback(async () => {
    const backendUrl = (import.meta.env.VITE_BACKEND_URL as string | undefined)?.trim();
    if (!backendUrl) {
      setReferencesError("Backend URL is not configured");
      return;
    }

    if (!courseId) {
      setReferencesError("Course id is missing");
      return;
    }

    const token = localStorage.getItem("authToken");
    if (!token) {
      setReferencesError("Access token is missing");
      return;
    }

    const controller = new AbortController();
    setIsLoadingReferences(true);
    setReferencesError(null);
    try {
      const url = new URL(`/api/v1/courses/${courseId}/references`, backendUrl).toString();
      const response = await fetch(url, {
        method: "GET",
        headers: { Authorization: `Bearer ${token}` },
        signal: controller.signal,
      });

      const data = await response.json().catch(() => null);
      if (!response.ok) {
        const message = extractErrorMessage(data, "Unable to load references");
        setReferencesError(message);
        toast({ title: message, variant: "destructive" });
        return;
      }

      if (!Array.isArray(data)) {
        setReferencesError("Unexpected response when loading references");
        toast({ title: "Unexpected response when loading references", variant: "destructive" });
        return;
      }

      setReferences(data);
    } catch (error) {
      if ((error as Error)?.name !== "AbortError") {
        setReferencesError("Unable to reach server");
        toast({ title: "Unable to reach server", variant: "destructive" });
      }
    } finally {
      setIsLoadingReferences(false);
    }

    return () => controller.abort();
  }, [courseId, toast]);

  useEffect(() => {
    void loadReferences();
  }, [loadReferences]);

  const handleRefProcess = async () => {
    if (refFiles.length === 0) return;

    const backendUrl = (import.meta.env.VITE_BACKEND_URL as string | undefined)?.trim();
    if (!backendUrl) {
      toast({ title: "Backend URL is not configured", variant: "destructive" });
      return;
    }

    if (!courseId) {
      toast({ title: "Course id is missing", variant: "destructive" });
      return;
    }

    const storedUser = localStorage.getItem("user");
    const parsedUser = storedUser ? JSON.parse(storedUser) : null;
    const userId = parsedUser?.id ?? parsedUser?.user_id;
    if (!userId) {
      toast({ title: "User id is missing", variant: "destructive" });
      return;
    }

    const token = localStorage.getItem("authToken");
    if (!token) {
      toast({ title: "Access token is missing", variant: "destructive" });
      return;
    }

    const buildS3Url = (bucket?: string, region?: string, key?: string) => {
      if (!bucket || !region || !key) return null;
      return `https://${bucket}.s3.${region}.amazonaws.com/${key}`;
    };

    setRefProcessing(true);

    try {
      for (const file of refFiles) {
        const presignedUrl = new URL("/api/v1/aws/bucket/presigned/for_upload", backendUrl).toString();
        const presignedResponse = await fetch(presignedUrl, {
          method: "GET",
          headers: {
            Authorization: `Bearer ${token}`,
          },
        });

        if (!presignedResponse.ok) {
          const data = await presignedResponse.json().catch(() => null);
          const message = extractErrorMessage(data, "Unable to get upload URL");
          toast({ title: message, variant: "destructive" });
          return;
        }

        const presignedData = await presignedResponse.json().catch(() => null);
        const uploadUrl = presignedData?.url;
        const uploadMethod = presignedData?.method || "PUT";
        if (!uploadUrl) {
          toast({ title: "Upload URL missing in response", variant: "destructive" });
          return;
        }


        console.log(file.type);
        const uploadResponse = await fetch(uploadUrl, {
          method: uploadMethod,
          headers: { "Content-Type": file.type || "application/pdf",  },
          body: file,
        });

        if (!uploadResponse.ok) {
          toast({ title: "Failed to upload file to storage", variant: "destructive" });
          return;
        }

        const pdfUrl = buildS3Url(presignedData?.bucket, presignedData?.region, presignedData?.key) || uploadUrl.split("?")[0];

        const submitResponse = await fetch(`${backendUrl.replace(/\/$/, "")}/api/v1/submit-reference`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify({
            course_id: courseId,
            user_id: userId,
            pdf_name: file.name,
            pdf_url: pdfUrl,
            material_type: "lecture",
          }),
        });

        if (!submitResponse.ok) {
          const data = await submitResponse.json().catch(() => null);
          const message = extractErrorMessage(data, "Unable to submit reference");
          toast({ title: message, variant: "destructive" });
          return;
        }
      }

      setRefDone(true);
      setActivePhase("upload-lectures");
      toast({ title: "Reference books uploaded" });
      setRefFiles([]);
      await loadReferences();
    } catch (error) {
      toast({ title: "Unable to upload reference books", variant: "destructive" });
    } finally {
      setRefProcessing(false);
    }
  };

  const handleLectureProcess = async () => {
    if (lectureFiles.length === 0) return;

    const backendUrl = (import.meta.env.VITE_BACKEND_URL as string | undefined)?.trim();
    if (!backendUrl) {
      toast({ title: "Backend URL is not configured", variant: "destructive" });
      return;
    }

    if (!courseId) {
      toast({ title: "Course id is missing", variant: "destructive" });
      return;
    }

    const storedUser = localStorage.getItem("user");
    const parsedUser = storedUser ? JSON.parse(storedUser) : null;
    const userId = parsedUser?.id ?? parsedUser?.user_id;
    if (!userId) {
      toast({ title: "User id is missing", variant: "destructive" });
      return;
    }

    const token = localStorage.getItem("authToken");
    if (!token) {
      toast({ title: "Access token is missing", variant: "destructive" });
      return;
    }

    const buildS3Url = (bucket?: string, region?: string, key?: string) => {
      if (!bucket || !region || !key) return null;
      return `https://${bucket}.s3.${region}.amazonaws.com/${key}`;
    };

    setLectureProcessing(true);

    try {
      for (const file of lectureFiles) {
        const presignedUrl = new URL("/api/v1/aws/bucket/presigned/for_upload", backendUrl).toString();
        const presignedResponse = await fetch(presignedUrl, {
          method: "GET",
          headers: {
            Authorization: `Bearer ${token}`,
          },
        });

        if (!presignedResponse.ok) {
          const data = await presignedResponse.json().catch(() => null);
          const message = extractErrorMessage(data, "Unable to get upload URL");
          toast({ title: message, variant: "destructive" });
          return;
        }

        const presignedData = await presignedResponse.json().catch(() => null);
        const uploadUrl = presignedData?.url;
        const uploadMethod = presignedData?.method || "PUT";
        if (!uploadUrl) {
          toast({ title: "Upload URL missing in response", variant: "destructive" });
          return;
        }

        console.log(await file.bytes());

        const uploadResponse = await fetch(uploadUrl, {
          method: uploadMethod,
          headers: { "Content-Type": file.type || "application/pdf" },
          body: file,
        });

        if (!uploadResponse.ok) {
          toast({ title: "Failed to upload file to storage", variant: "destructive" });
          return;
        }

        const pdfUrl = buildS3Url(presignedData?.bucket, presignedData?.region, presignedData?.key) || uploadUrl.split("?")[0];

        const submitResponse = await fetch(`${backendUrl.replace(/\/$/, "")}/api/v1/submit-reference`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify({
            course_id: courseId,
            user_id: userId,
            pdf_name: file.name,
            pdf_url: pdfUrl,
            material_type: "lecture",
          }),
        });

        if (!submitResponse.ok) {
          const data = await submitResponse.json().catch(() => null);
          const message = extractErrorMessage(data, "Unable to submit lecture notes");
          toast({ title: message, variant: "destructive" });
          return;
        }
      }

      setLectureDone(true);
      setActivePhase("mindmap");
      toast({ title: "Lecture materials uploaded" });
      setLectureFiles([]);
      await loadReferences();
    } catch (error) {
      toast({ title: "Unable to upload lecture materials", variant: "destructive" });
    } finally {
      setLectureProcessing(false);
    }
  };

  // Stub fetch to post data to backend data analysis server
  const postToBackendAnalysisServer = async (data: {
    courseId: string;
    userId: number | string;
    fileNames: string[];
    fileUrls: string[];
    uploadedAt: string;
  }) => {
    // TODO: Replace with actual backend data analysis server URL
    const analysisServerUrl = import.meta.env.VITE_BACKEND_DATA_ANALYSIS_URL || "https://api.analysis.example.com";

    try {
      const response = await fetch(`${analysisServerUrl}/api/v1/analyze-wrong-questions`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${localStorage.getItem("authToken")}`,
        },
        body: JSON.stringify(data),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => null);
        throw new Error(errorData?.message || "Failed to submit for analysis");
      }

      return await response.json();
    } catch (error) {
      console.error("Error posting to analysis server:", error);
      throw error;
    }
  };

  const handleWrongQuestionsProcess = async () => {
    if (wrongQuestionsFiles.length === 0) return;

    const backendUrl = (import.meta.env.VITE_BACKEND_URL as string | undefined)?.trim();
    if (!backendUrl) {
      toast({ title: "Backend URL is not configured", variant: "destructive" });
      return;
    }

    if (!courseId) {
      toast({ title: "Course id is missing", variant: "destructive" });
      return;
    }

    const storedUser = localStorage.getItem("user");
    const parsedUser = storedUser ? JSON.parse(storedUser) : null;
    const userId = parsedUser?.id ?? parsedUser?.user_id;
    if (!userId) {
      toast({ title: "User id is missing", variant: "destructive" });
      return;
    }

    const token = localStorage.getItem("authToken");
    if (!token) {
      toast({ title: "Access token is missing", variant: "destructive" });
      return;
    }

    const buildS3Url = (bucket?: string, region?: string, key?: string) => {
      if (!bucket || !region || !key) return null;
      return `https://${bucket}.s3.${region}.amazonaws.com/${key}`;
    };

    setWrongQuestionsProcessing(true);

    const uploadedFileUrls: string[] = [];
    const uploadedFileNames: string[] = [];

    try {
      for (const file of wrongQuestionsFiles) {
        // Step 1: Get pre-signed S3 URL from backend
        const presignedUrl = new URL("/api/v1/aws/bucket/presigned/for_upload", backendUrl).toString();
        const presignedResponse = await fetch(presignedUrl, {
          method: "GET",
          headers: {
            Authorization: `Bearer ${token}`,
          },
        });

        if (!presignedResponse.ok) {
          const data = await presignedResponse.json().catch(() => null);
          const message = extractErrorMessage(data, "Unable to get upload URL");
          toast({ title: message, variant: "destructive" });
          return;
        }

        const presignedData = await presignedResponse.json().catch(() => null);
        const uploadUrl = presignedData?.url;
        const uploadMethod = presignedData?.method || "PUT";
        if (!uploadUrl) {
          toast({ title: "Upload URL missing in response", variant: "destructive" });
          return;
        }

        // Step 2: Upload file to S3
        const uploadResponse = await fetch(uploadUrl, {
          method: uploadMethod,
          headers: { "Content-Type": file.type || "application/pdf" },
          body: file,
        });

        if (!uploadResponse.ok) {
          toast({ title: "Failed to upload file to storage", variant: "destructive" });
          return;
        }

        const fileUrl = buildS3Url(presignedData?.bucket, presignedData?.region, presignedData?.key) || uploadUrl.split("?")[0];
        uploadedFileUrls.push(fileUrl);
        uploadedFileNames.push(file.name);

        // Step 3: Submit reference to backend
        const submitResponse = await fetch(`${backendUrl.replace(/\/$/, "")}/api/v1/submit-reference`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify({
            course_id: courseId,
            user_id: userId,
            pdf_name: file.name,
            pdf_url: fileUrl,
            material_type: "assignment",
          }),
        });

        if (!submitResponse.ok) {
          const data = await submitResponse.json().catch(() => null);
          const message = extractErrorMessage(data, "Unable to submit wrong questions");
          toast({ title: message, variant: "destructive" });
          return;
        }
      }

      // Step 4: Post data to backend data analysis server (stub)
      try {
        await postToBackendAnalysisServer({
          courseId,
          userId,
          fileNames: uploadedFileNames,
          fileUrls: uploadedFileUrls,
          uploadedAt: new Date().toISOString(),
        });
        toast({ title: "Wrong questions uploaded and sent for analysis" });
      } catch (analysisError) {
        // Still mark as done even if analysis server fails
        toast({ title: "Files uploaded, but analysis server is unavailable", variant: "destructive" });
      }

      setWrongQuestionsDone(true);
      setWrongQuestionsFiles([]);
      await loadReferences();
    } catch (error) {
      toast({ title: "Unable to upload wrong questions", variant: "destructive" });
    } finally {
      setWrongQuestionsProcessing(false);
    }
  };

  // Quiz configuration handlers
  const handleTopicToggle = (topic: string) => {
    setQuizConfig((prev) => ({
      ...prev,
      topics: prev.topics.includes(topic)
        ? prev.topics.filter((t) => t !== topic)
        : [...prev.topics, topic],
    }));
  };

  const handleGenerateQuiz = async () => {
    if (quizConfig.topics.length === 0) {
      toast({ title: "Please select at least one topic", variant: "destructive" });
      return;
    }

    setIsGeneratingQuiz(true);
    setQuizState("loading");

    try {
      const backendUrl = (import.meta.env.VITE_BACKEND_URL as string | undefined)?.trim();
      const token = localStorage.getItem("authToken");

      if (!backendUrl || !token || !courseId) {
        toast({ title: "Missing configuration", variant: "destructive" });
        setQuizState("idle");
        return;
      }

      const response = await fetch(`${backendUrl.replace(/\/$/, "")}/api/v1/courses/${courseId}/quiz`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          topics: quizConfig.topics,
          num_questions: quizConfig.num_questions,
          difficulty: quizConfig.difficulty,
        }),
      });

      if (!response.ok) {
        const data = await response.json().catch(() => null);
        const message = extractErrorMessage(data, "Unable to generate quiz");
        toast({ title: message, variant: "destructive" });
        setQuizState("idle");
        return;
      }

      const data: QuizData = await response.json();
      setQuizData(data);
      setCurrentQuestionIndex(0);
      setUserAnswers({});
      setShowExplanation(false);
      setQuizState("active");
      setIsQuizConfigOpen(false);
      toast({ title: "Quiz generated successfully!" });
    } catch (error) {
      toast({ title: "Unable to generate quiz", variant: "destructive" });
      setQuizState("idle");
    } finally {
      setIsGeneratingQuiz(false);
    }
  };

  // Quiz navigation and answer handlers
  const handleSelectAnswer = (answer: string) => {
    if (showExplanation) return; // Don't allow changing answer after viewing explanation
    setUserAnswers((prev) => ({
      ...prev,
      [currentQuestionIndex]: answer,
    }));
  };

  const handleNextQuestion = () => {
    if (!quizData) return;
    setShowExplanation(false);
    if (currentQuestionIndex < quizData.questions.length - 1) {
      setCurrentQuestionIndex((prev) => prev + 1);
    }
  };

  const handlePreviousQuestion = () => {
    setShowExplanation(false);
    if (currentQuestionIndex > 0) {
      setCurrentQuestionIndex((prev) => prev - 1);
    }
  };

  const handleShowExplanation = () => {
    setShowExplanation(true);
  };

  const handleSubmitQuiz = () => {
    setQuizState("completed");
  };

  const handleRestartQuiz = () => {
    setQuizState("idle");
    setQuizData(null);
    setCurrentQuestionIndex(0);
    setUserAnswers({});
    setShowExplanation(false);
  };

  const calculateScore = () => {
    if (!quizData) return { correct: 0, total: 0, percentage: 0 };
    let correct = 0;
    quizData.questions.forEach((q, index) => {
      if (userAnswers[index] === q.answer) {
        correct++;
      }
    });
    const total = quizData.questions.length;
    const percentage = Math.round((correct / total) * 100);
    return { correct, total, percentage };
  };

  const completedPhases = new Set<Phase>();
  if (refDone) completedPhases.add("upload-refs");
  if (lectureDone) completedPhases.add("upload-lectures");
  if (wrongQuestionsDone) completedPhases.add("wrong-questions");

  return (
    <div className="flex min-h-screen flex-col bg-background">
      {/* Top bar */}
      <AppNavbar
        className="flex items-center justify-between border-b border-border px-6 py-4"
        left={
          <>
            <Button variant="ghost" size="icon" onClick={() => navigate("/")}>
              <ArrowLeft className="h-5 w-5" />
            </Button>
            <h1 className="text-lg font-semibold text-foreground">
              {isLoadingCourse ? (
                <span className="flex items-center gap-2">
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Loading...
                </span>
              ) : (
                courseTitle
              )}
            </h1>
          </>
        }
      />

      {/* Phase tabs */}
      <div className="flex overflow-x-auto border-b border-border px-4">
        {phases.map((phase) => {
          const isActive = activePhase === phase.key;
          const isDone = completedPhases.has(phase.key);
          return (
            <button
              key={phase.key}
              onClick={() => setActivePhase(phase.key)}
              className={`relative flex shrink-0 items-center gap-2 px-4 py-3 text-sm border-b-2 transition-colors ${
                isActive ? "border-primary text-primary font-medium" : "border-transparent text-muted-foreground hover:text-foreground"
              }`}
            >
              <div className="relative">
                <phase.icon className={`h-4 w-4 ${isActive ? "text-primary" : isDone ? "text-primary" : ""}`} />
                {isDone && <CheckCircle2 className="absolute -top-1 -right-1 h-3 w-3 text-primary" />}
              </div>
              {phase.label}
            </button>
          );
        })}
      </div>

      {/* Content area */}
      <main className="flex-1 overflow-auto p-6 lg:p-10">
        <div className="mx-auto max-w-3xl">
            <AnimatePresence mode="wait">
              <motion.div
                key={activePhase}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
                transition={{ duration: 0.3 }}
              >
                {activePhase === "upload-refs" && (
                  <UploadPanel
                    title="Upload Reference Books"
                    description="Upload your reference textbooks and readings. AI will generate an overview mindmap of the course structure."
                    files={refFiles}
                    onDrop={(f) => setRefFiles((prev) => [...prev, ...f])}
                    onRemove={(i) => setRefFiles((prev) => prev.filter((_, j) => j !== i))}
                    onProcess={handleRefProcess}
                    isProcessing={refProcessing}
                    isComplete={refDone}
                    buttonLabel="Generate Overview Mindmap"
                  />
                )}

                {activePhase === "upload-refs" && (
                  <div className="mt-8 rounded-xl border border-border bg-card p-6">
                    <div className="flex items-center justify-between mb-4">
                      <h3 className="text-lg font-semibold text-foreground">Uploaded references</h3>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={loadReferences}
                        disabled={isLoadingReferences}
                      >
                        Refresh
                      </Button>
                    </div>
                    {isLoadingReferences ? (
                      <p className="text-sm text-muted-foreground">Loading references...</p>
                    ) : references.length === 0 ? (
                      <p className="text-sm text-muted-foreground">
                        {referencesError || "No references uploaded yet."}
                      </p>
                    ) : (
                      <div className="space-y-3">
                        {references.map((ref, index) => (
                          <div key={`${ref.pdf_name}-${index}`} className="flex items-center gap-3 rounded-lg border border-border bg-background p-3">
                            <FileText className="h-5 w-5 text-primary" />
                            <div className="flex-1 min-w-0">
                              <p className="text-sm font-medium text-foreground truncate">{ref.pdf_name}</p>
                              <p className="text-xs text-muted-foreground">{ref.material_type || "reference"}</p>
                            </div>
                            {ref.pdf_url ? (
                              <a
                                href={ref.pdf_url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="text-xs font-medium text-primary hover:underline"
                              >
                                View
                              </a>
                            ) : null}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}

                {activePhase === "upload-lectures" && (
                  <UploadPanel
                    title="Upload Lecture Materials"
                    description="Upload lecture slides, notes, assignments and past papers. AI will extract relevant content and append new nodes to your mindmap."
                    files={lectureFiles}
                    onDrop={(f) => setLectureFiles((prev) => [...prev, ...f])}
                    onRemove={(i) => setLectureFiles((prev) => prev.filter((_, j) => j !== i))}
                    onProcess={handleLectureProcess}
                    isProcessing={lectureProcessing}
                    isComplete={lectureDone}
                    buttonLabel="Refine Mindmap"
                  />
                )}

                {activePhase === "mindmap" && (
                  <MindmapViewer data={DEMO_NEO4J_MINDMAP_COMPATIBLE} />
                )}

                {activePhase === "notes" && (
                  <div>
                    <div className="flex items-center justify-between mb-6">
                      <div>
                        <h2 className="text-2xl font-bold text-foreground">Study Notes</h2>
                        <p className="text-muted-foreground">AI-generated notes from your mindmap structure.</p>
                      </div>
                      <Button variant="hero" size="sm">
                        <Sparkles className="mr-1 h-4 w-4" />
                        Generate Notes
                      </Button>
                    </div>
                    <div className="rounded-xl border border-border bg-card p-8 [&_h1]:text-2xl [&_h1]:font-bold [&_h1]:text-foreground [&_h1]:mb-6 [&_h2]:text-xl [&_h2]:font-semibold [&_h2]:text-foreground [&_h2]:mt-8 [&_h2]:mb-3 [&_h3]:text-base [&_h3]:font-medium [&_h3]:text-foreground [&_h3]:mt-4 [&_h3]:mb-2 [&_ul]:space-y-1 [&_li]:text-muted-foreground [&_li]:text-sm">
                      <ReactMarkdown>{DEMO_MARKDOWN}</ReactMarkdown>
                    </div>
                  </div>
                )}

                {activePhase === "quiz" && (
                  <div>
                    {/* Idle State - Show config button */}
                    {quizState === "idle" && (
                      <div className="flex flex-col items-center justify-center py-20 text-center">
                        <HelpCircle className="h-16 w-16 text-muted-foreground mb-4" />
                        <h2 className="text-2xl font-bold text-foreground mb-2">Quiz Mode</h2>
                        <p className="text-muted-foreground mb-6 max-w-md">
                          Test your knowledge with AI-generated questions based on your mindmap and notes.
                        </p>
                        <Button variant="hero" size="lg" onClick={() => setIsQuizConfigOpen(true)}>
                          <Sparkles className="mr-2 h-5 w-5" />
                          Configure & Start Quiz
                        </Button>
                      </div>
                    )}

                    {/* Loading State */}
                    {quizState === "loading" && (
                      <div className="flex flex-col items-center justify-center py-20 text-center">
                        <Loader2 className="h-16 w-16 text-primary mb-4 animate-spin" />
                        <h2 className="text-2xl font-bold text-foreground mb-2">Generating Quiz...</h2>
                        <p className="text-muted-foreground max-w-md">
                          AI is creating personalized questions based on your selected topics.
                        </p>
                      </div>
                    )}

                    {/* Active Quiz State */}
                    {quizState === "active" && quizData && quizData.questions.length > 0 && (
                      <div className="max-w-2xl mx-auto">
                        {/* Progress Header */}
                        <div className="mb-6">
                          <div className="flex items-center justify-between mb-2">
                            <span className="text-sm font-medium text-muted-foreground">
                              Question {currentQuestionIndex + 1} of {quizData.questions.length}
                            </span>
                            <span className="text-sm font-medium text-muted-foreground">
                              {Object.keys(userAnswers).length} answered
                            </span>
                          </div>
                          <div className="w-full bg-muted rounded-full h-2">
                            <div
                              className="bg-primary h-2 rounded-full transition-all duration-300"
                              style={{
                                width: `${((currentQuestionIndex + 1) / quizData.questions.length) * 100}%`,
                              }}
                            />
                          </div>
                        </div>

                        {/* Question Card */}
                        <motion.div
                          key={currentQuestionIndex}
                          initial={{ opacity: 0, x: 20 }}
                          animate={{ opacity: 1, x: 0 }}
                          exit={{ opacity: 0, x: -20 }}
                          className="rounded-xl border border-border bg-card p-6 mb-6"
                        >
                          <h3 className="text-lg font-semibold text-foreground mb-6">
                            {quizData.questions[currentQuestionIndex].question}
                          </h3>

                          {/* Options */}
                          <div className="space-y-3">
                            {quizData.questions[currentQuestionIndex].options.map((option, idx) => {
                              const isSelected = userAnswers[currentQuestionIndex] === option;
                              const isCorrect = option === quizData.questions[currentQuestionIndex].answer;
                              const showResult = showExplanation;

                              let optionClass = "border-border hover:border-primary/50 hover:bg-muted/50";
                              if (isSelected && !showResult) {
                                optionClass = "border-primary bg-primary/10";
                              } else if (showResult && isCorrect) {
                                optionClass = "border-green-500 bg-green-500/10";
                              } else if (showResult && isSelected && !isCorrect) {
                                optionClass = "border-red-500 bg-red-500/10";
                              }

                              return (
                                <button
                                  key={idx}
                                  onClick={() => handleSelectAnswer(option)}
                                  disabled={showExplanation}
                                  className={`w-full text-left p-4 rounded-lg border-2 transition-all ${optionClass} ${
                                    showExplanation ? "cursor-default" : "cursor-pointer"
                                  }`}
                                >
                                  <div className="flex items-center gap-3">
                                    <span className="flex-shrink-0 w-8 h-8 rounded-full border-2 border-current flex items-center justify-center text-sm font-medium">
                                      {String.fromCharCode(65 + idx)}
                                    </span>
                                    <span className="text-foreground">{option}</span>
                                    {showResult && isCorrect && (
                                      <CheckCircle2 className="ml-auto h-5 w-5 text-green-500" />
                                    )}
                                    {showResult && isSelected && !isCorrect && (
                                      <AlertCircle className="ml-auto h-5 w-5 text-red-500" />
                                    )}
                                  </div>
                                </button>
                              );
                            })}
                          </div>

                          {/* Explanation */}
                          {showExplanation && (
                            <motion.div
                              initial={{ opacity: 0, height: 0 }}
                              animate={{ opacity: 1, height: "auto" }}
                              className="mt-6 p-4 rounded-lg bg-muted"
                            >
                              <p className="text-sm font-medium text-foreground mb-1">Explanation:</p>
                              <p className="text-sm text-muted-foreground">
                                {quizData.questions[currentQuestionIndex].explanation}
                              </p>
                            </motion.div>
                          )}
                        </motion.div>

                        {/* Navigation Buttons */}
                        <div className="flex items-center justify-between">
                          <Button
                            variant="outline"
                            onClick={handlePreviousQuestion}
                            disabled={currentQuestionIndex === 0}
                          >
                            <ChevronRight className="h-4 w-4 mr-1 rotate-180" />
                            Previous
                          </Button>

                          <div className="flex gap-2">
                            {!showExplanation && userAnswers[currentQuestionIndex] && (
                              <Button variant="outline" onClick={handleShowExplanation}>
                                Check Answer
                              </Button>
                            )}

                            {currentQuestionIndex === quizData.questions.length - 1 ? (
                              <Button
                                variant="hero"
                                onClick={handleSubmitQuiz}
                                disabled={Object.keys(userAnswers).length < quizData.questions.length}
                              >
                                Submit Quiz
                              </Button>
                            ) : (
                              <Button variant="hero" onClick={handleNextQuestion}>
                                Next
                                <ChevronRight className="h-4 w-4 ml-1" />
                              </Button>
                            )}
                          </div>
                        </div>

                        {/* Question Navigator */}
                        <div className="mt-8 p-4 rounded-xl border border-border bg-card">
                          <p className="text-sm font-medium text-muted-foreground mb-3">Question Navigator</p>
                          <div className="flex flex-wrap gap-2">
                            {quizData.questions.map((_, idx) => {
                              const isAnswered = userAnswers[idx] !== undefined;
                              const isCurrent = idx === currentQuestionIndex;
                              return (
                                <button
                                  key={idx}
                                  onClick={() => {
                                    setCurrentQuestionIndex(idx);
                                    setShowExplanation(false);
                                  }}
                                  className={`w-8 h-8 rounded-lg text-sm font-medium transition-all ${
                                    isCurrent
                                      ? "bg-primary text-primary-foreground"
                                      : isAnswered
                                      ? "bg-primary/20 text-primary"
                                      : "bg-muted text-muted-foreground hover:bg-muted/80"
                                  }`}
                                >
                                  {idx + 1}
                                </button>
                              );
                            })}
                          </div>
                        </div>
                      </div>
                    )}

                    {/* Completed State - Show Results */}
                    {quizState === "completed" && quizData && (
                      <div className="max-w-2xl mx-auto">
                        <div className="text-center mb-8">
                          <div className="inline-flex items-center justify-center w-20 h-20 rounded-full bg-primary/10 mb-4">
                            <Award className="h-10 w-10 text-primary" />
                          </div>
                          <h2 className="text-2xl font-bold text-foreground mb-2">Quiz Completed!</h2>
                          <p className="text-muted-foreground">Here's how you did:</p>
                        </div>

                        {/* Score Card */}
                        <div className="rounded-xl border border-border bg-card p-8 mb-6 text-center">
                          <div className="text-5xl font-bold text-primary mb-2">
                            {calculateScore().percentage}%
                          </div>
                          <p className="text-lg text-muted-foreground">
                            {calculateScore().correct} out of {calculateScore().total} correct
                          </p>
                          <div className="mt-4 w-full bg-muted rounded-full h-3">
                            <div
                              className={`h-3 rounded-full transition-all duration-500 ${
                                calculateScore().percentage >= 70
                                  ? "bg-green-500"
                                  : calculateScore().percentage >= 50
                                  ? "bg-yellow-500"
                                  : "bg-red-500"
                              }`}
                              style={{ width: `${calculateScore().percentage}%` }}
                            />
                          </div>
                        </div>

                        {/* Results Detail */}
                        <div className="space-y-4 mb-6">
                          <h3 className="text-lg font-semibold text-foreground">Review Answers</h3>
                          {quizData.questions.map((q, idx) => {
                            const userAnswer = userAnswers[idx];
                            const isCorrect = userAnswer === q.answer;
                            return (
                              <div
                                key={idx}
                                className={`rounded-lg border-2 p-4 ${
                                  isCorrect ? "border-green-500/30 bg-green-500/5" : "border-red-500/30 bg-red-500/5"
                                }`}
                              >
                                <div className="flex items-start gap-3">
                                  <span
                                    className={`flex-shrink-0 w-6 h-6 rounded-full flex items-center justify-center text-xs font-medium ${
                                      isCorrect
                                        ? "bg-green-500 text-white"
                                        : "bg-red-500 text-white"
                                    }`}
                                  >
                                    {idx + 1}
                                  </span>
                                  <div className="flex-1">
                                    <p className="font-medium text-foreground mb-2">{q.question}</p>
                                    <p className="text-sm text-muted-foreground">
                                      Your answer:{" "}
                                      <span className={isCorrect ? "text-green-600" : "text-red-600"}>
                                        {userAnswer || "Not answered"}
                                      </span>
                                    </p>
                                    {!isCorrect && (
                                      <p className="text-sm text-green-600">
                                        Correct answer: {q.answer}
                                      </p>
                                    )}
                                    <p className="text-sm text-muted-foreground mt-2 italic">
                                      {q.explanation}
                                    </p>
                                  </div>
                                </div>
                              </div>
                            );
                          })}
                        </div>

                        {/* Action Buttons */}
                        <div className="flex justify-center gap-4">
                          <Button variant="outline" onClick={handleRestartQuiz}>
                            <ArrowLeft className="h-4 w-4 mr-2" />
                            New Quiz
                          </Button>
                          <Button variant="hero" onClick={() => setIsQuizConfigOpen(true)}>
                            <Sparkles className="h-4 w-4 mr-2" />
                            Try Again with Same Settings
                          </Button>
                        </div>
                      </div>
                    )}

                    {/* Quiz Configuration Dialog */}
                    <Dialog open={isQuizConfigOpen} onOpenChange={setIsQuizConfigOpen}>
                      <DialogContent className="sm:max-w-[500px]">
                        <DialogHeader>
                          <DialogTitle>Configure Your Quiz</DialogTitle>
                          <DialogDescription>
                            Select topics, number of questions, and difficulty level.
                          </DialogDescription>
                        </DialogHeader>

                        <div className="space-y-6 py-4">
                          {/* Topics Selection */}
                          <div className="space-y-3">
                            <Label className="text-sm font-medium">Topics</Label>
                            <div className="grid grid-cols-2 gap-2 max-h-48 overflow-y-auto p-1">
                              {AVAILABLE_TOPICS.map((topic) => (
                                <div key={topic} className="flex items-center space-x-2">
                                  <Checkbox
                                    id={`topic-${topic}`}
                                    checked={quizConfig.topics.includes(topic)}
                                    onCheckedChange={() => handleTopicToggle(topic)}
                                  />
                                  <Label
                                    htmlFor={`topic-${topic}`}
                                    className="text-sm font-normal cursor-pointer"
                                  >
                                    {topic}
                                  </Label>
                                </div>
                              ))}
                            </div>
                            {quizConfig.topics.length > 0 && (
                              <p className="text-xs text-muted-foreground">
                                {quizConfig.topics.length} topic{quizConfig.topics.length > 1 ? "s" : ""} selected
                              </p>
                            )}
                          </div>

                          {/* Number of Questions */}
                          <div className="space-y-3">
                            <div className="flex items-center justify-between">
                              <Label className="text-sm font-medium">Number of Questions</Label>
                              <span className="text-sm font-bold text-primary">{quizConfig.num_questions}</span>
                            </div>
                            <Slider
                              value={[quizConfig.num_questions]}
                              onValueChange={(value) =>
                                setQuizConfig((prev) => ({ ...prev, num_questions: value[0] }))
                              }
                              min={1}
                              max={40}
                              step={1}
                              className="w-full"
                            />
                            <div className="flex justify-between text-xs text-muted-foreground">
                              <span>1</span>
                              <span>40</span>
                            </div>
                          </div>

                          {/* Difficulty Selection */}
                          <div className="space-y-3">
                            <Label className="text-sm font-medium">Difficulty</Label>
                            <Select
                              value={quizConfig.difficulty}
                              onValueChange={(value: Difficulty) =>
                                setQuizConfig((prev) => ({ ...prev, difficulty: value }))
                              }
                            >
                              <SelectTrigger className="w-full">
                                <SelectValue placeholder="Select difficulty" />
                              </SelectTrigger>
                              <SelectContent>
                                {DIFFICULTY_OPTIONS.map((option) => (
                                  <SelectItem key={option.value} value={option.value}>
                                    {option.label}
                                  </SelectItem>
                                ))}
                              </SelectContent>
                            </Select>
                          </div>
                        </div>

                        <DialogFooter>
                          <Button
                            variant="outline"
                            onClick={() => setIsQuizConfigOpen(false)}
                            disabled={isGeneratingQuiz}
                          >
                            Cancel
                          </Button>
                          <Button
                            variant="hero"
                            onClick={handleGenerateQuiz}
                            disabled={quizConfig.topics.length === 0 || isGeneratingQuiz}
                          >
                            {isGeneratingQuiz ? (
                              <>
                                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                                Generating...
                              </>
                            ) : (
                              <>
                                <Sparkles className="mr-2 h-4 w-4" />
                                Generate Quiz
                              </>
                            )}
                          </Button>
                        </DialogFooter>
                      </DialogContent>
                    </Dialog>
                  </div>
                )}

                {activePhase === "podcast" && (
                  <div className="flex flex-col items-center justify-center py-20 text-center">
                    <Mic className="h-16 w-16 text-muted-foreground mb-4" />
                    <h2 className="text-2xl font-bold text-foreground mb-2">Study Podcast</h2>
                    <p className="text-muted-foreground mb-6 max-w-md">
                      Generate an audio podcast that summarizes your course content for on-the-go studying.
                    </p>
                    <Button variant="hero" size="lg">
                      <Sparkles className="mr-2 h-5 w-5" />
                      Generate Podcast
                    </Button>
                  </div>
                )}

                {activePhase === "qualification" && (
                  <div>
                    <div className="mb-6">
                      <h2 className="text-2xl font-bold text-foreground mb-1">Recommended Qualifications</h2>
                      <p className="text-muted-foreground">Based on your learning progress in this course, here are official certifications you may be ready for.</p>
                    </div>
                    <div className="space-y-4">
                      {DEMO_QUALIFICATIONS.map((qual, i) => (
                        <motion.div
                          key={i}
                          initial={{ opacity: 0, y: 12 }}
                          animate={{ opacity: 1, y: 0 }}
                          transition={{ delay: i * 0.08 }}
                          className="rounded-xl border border-border bg-card p-5 hover:border-primary/30 transition-colors"
                        >
                          <div className="flex items-start justify-between gap-4 mb-3">
                            <div className="flex-1">
                              <h3 className="font-semibold text-foreground text-base">{qual.name}</h3>
                              <p className="text-sm text-muted-foreground">{qual.provider}</p>
                            </div>
                            <div className="flex items-center gap-1.5 rounded-full bg-primary/10 px-3 py-1 shrink-0">
                              <TrendingUp className="h-3.5 w-3.5 text-primary" />
                              <span className="text-sm font-bold text-primary">{qual.match}%</span>
                            </div>
                          </div>
                          <p className="text-sm text-muted-foreground mb-3">{qual.description}</p>
                          <div className="flex flex-wrap gap-1.5 mb-3">
                            {qual.topics.map((topic) => (
                              <span key={topic} className="rounded-full bg-muted px-2.5 py-0.5 text-xs text-muted-foreground">{topic}</span>
                            ))}
                          </div>
                          <div className="flex items-center justify-between">
                            <div className="flex items-center gap-4 text-xs text-muted-foreground">
                              <span className="flex items-center gap-1"><Calendar className="h-3.5 w-3.5" />{qual.nextDate}</span>
                              <span className="flex items-center gap-1"><MapPin className="h-3.5 w-3.5" />{qual.format}</span>
                            </div>
                            <a href={qual.url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-xs font-medium text-primary hover:underline">
                              Learn more <ExternalLink className="h-3 w-3" />
                            </a>
                          </div>
                        </motion.div>
                      ))}
                    </div>
                  </div>
                )}

                {activePhase === "wrong-questions" && (
                  <UploadPanel
                    title="Upload Wrong Questions"
                    description="Upload your wrong questions or incorrect answers. AI will analyze patterns and suggest areas for improvement."
                    files={wrongQuestionsFiles}
                    onDrop={(f) => setWrongQuestionsFiles((prev) => [...prev, ...f])}
                    onRemove={(i) => setWrongQuestionsFiles((prev) => prev.filter((_, j) => j !== i))}
                    onProcess={handleWrongQuestionsProcess}
                    isProcessing={wrongQuestionsProcessing}
                    isComplete={wrongQuestionsDone}
                    buttonLabel="Upload & Analyze"
                  />
                )}
              </motion.div>
            </AnimatePresence>
          </div>
        </main>
    </div>
  );
}
