// ── Gmail trace / debug types ──────────────────────────────────────────────────

export interface AttachmentInfo {
  filename: string;
  mime_type: string;
  size_bytes: number;
  has_attachment_id: boolean;
  content_downloaded: boolean;
}

export type EmailDecision =
  | "auto_accept"
  | "manual_review"
  | "rejected"
  | "junk"
  | "own_email"
  | "already_imported"
  | "no_content"
  | "error"
  | "already_traced";

export interface EmailTrace {
  id: number;
  gmail_message_id: string;
  sender_email: string;
  sender_name: string;
  sender_raw: string;
  subject: string;
  body_preview: string;
  body_full?: string;
  sender_blocked: boolean;
  block_reason: string | null;
  attachments_info: AttachmentInfo[];
  score: number;
  signals: string[];
  decision: EmailDecision;
  skip_reason: string | null;
  candidate_id: number | null;
  review_status: "pending" | "approved" | "dismissed" | null;
  review_decision: string | null;
  review_notes: string | null;
  reviewed_at: string | null;
  checked_at: string;
}

export interface TracesSummary {
  total: number;
  auto_accept: number;
  manual_review: number;
  rejected: number;
  junk: number;
  already_imported: number;
  own_email: number;
  no_content: number;
  error: number;
}

export interface TestScoreResult {
  sender_check: { blocked: boolean; matched_pattern: string | null; matched_domain: string | null };
  attachments: { resume_files: string[]; other_files: string[] };
  score: number;
  signals: string[];
  decision: EmailDecision;
  decision_label: string;
  thresholds: { auto_accept: number; manual_review_min: number };
}

// ── End gmail trace types ──────────────────────────────────────────────────────

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: "admin" | "hr" | "recruiter" | "backend_interviewer" | "frontend_interviewer";
  department?: string;
  is_active: boolean;
}

export interface Candidate {
  id: number;
  name?: string;
  first_name?: string;
  last_name?: string;
  email: string;
  phone?: string;
  location?: string;
  linkedin_url?: string;
  github_url?: string;
  skills: string[];
  experience_years: number;
  education: Education[];
  work_experience: WorkExperience[];
  projects: Project[];
  certifications: Certification[];
  languages?: string[];
  department?: string;
  status: CandidateStatus;
  ai_summary?: string;
  match_score?: number;
  strengths?: string[];
  skill_gaps?: string[];
  ai_recommendation?: string;
  is_reapplicant: boolean;
  reapplication_count?: number;
  scheduling_preferences?: Record<string, unknown>;
  communication_history?: CommunicationEvent[];
  created_at?: string;
}

export type CandidateStatus =
  | "applied"
  | "screening"
  | "shortlisted"
  | "interview_scheduled"
  | "interviewed"
  | "offer_sent"
  | "hired"
  | "rejected"
  | "withdrawn";

export interface Education {
  institution: string;
  degree: string;
  field: string;
  year?: number;
}

export interface WorkExperience {
  company: string;
  title: string;
  start_date: string;
  end_date?: string;
  responsibilities: string[];
}

export interface Project {
  name: string;
  description: string;
  technologies: string[];
}

export interface Certification {
  name: string;
  issuer: string;
  year?: number;
}

export interface CommunicationEvent {
  type: string;
  sent_at: string;
  job_title?: string;
  status?: string;
  subject?: string;
}

export interface Job {
  id: number;
  title: string;
  department: string;
  description: string;
  requirements: string;
  required_skills: string[];
  nice_to_have_skills?: string[];
  experience_level: string;
  min_experience_years: number;
  location?: string;
  remote_allowed: boolean;
  salary_min?: number;
  salary_max?: number;
  status: "open" | "paused" | "closed" | "filled";
  created_at?: string;
}

export interface Interview {
  id: number;
  candidate_id: number;
  candidate_name?: string;
  interviewer_id?: number;
  job_id?: number;
  job_title?: string;
  interview_type: string;
  status: string;
  scheduled_at?: string;
  duration_minutes: number;
  meeting_link?: string;
  preparation_brief?: string;
  suggested_questions?: string[];
  feedback?: string;
  rating?: number;
  outcome?: string;
}

export interface FinalizedCandidate {
  application_id: number;
  candidate_id: number;
  name: string;
  email: string;
  phone?: string;
  skills: string[];
  experience_years: number;
  department?: string;
  match_score?: number;
  ai_summary?: string;
  is_reapplicant: boolean;
  reapplication_count: number;
  location?: string;
  linkedin_url?: string;
  education: Education[];
  work_experience: WorkExperience[];
  interview_date?: string;
  interview_time?: string;
  interview_mode?: string;
  current_round: number;
  technical_rating?: number;
  communication_rating?: number;
  problem_solving_rating?: number;
  overall_recommendation?: string;
  interview_notes?: string;
  recruiter_decision?: string;
  recruiter_notes?: string;
  final_hr_decision: string;
  applied_at?: string;
  updated_at?: string;
}

export interface DashboardStats {
  total_candidates: number;
  total_active_jobs: number;
  upcoming_interviews: number;
  reapplicants: number;
  average_match_score: number;
  by_status: Record<string, number>;
  by_department: Record<string, number>;
  hiring_funnel: Record<string, number>;
}

export interface ApplicationHistory {
  id: number;
  job_title?: string;
  application_date: string;
  outcome?: string;
  rejection_reason?: string;
  skills_at_time: string[];
  certifications_at_time: string[];
  match_score_at_time?: number;
  ai_growth_analysis?: string;
}

export interface AuditLog {
  id: number;
  user_id?: number;
  action: string;
  resource_type?: string;
  resource_id?: number;
  details?: Record<string, unknown>;
  timestamp?: string;
}
