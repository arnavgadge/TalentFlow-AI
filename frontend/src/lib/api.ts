import axios from "axios";

// Use relative URL so requests go through Next.js rewrites (avoids CORS entirely)
// next.config.ts rewrites /api/* → backend
const BASE_URL = typeof window === "undefined"
  ? `${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/api/v1`
  : "/api/v1";

export const api = axios.create({
  baseURL: BASE_URL,
  headers: { "Content-Type": "application/json" },
});

// Attach JWT token from localStorage
api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("token");
    if (token) config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle 401 — redirect to login only when not already on the login page
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (
      error.response?.status === 401 &&
      typeof window !== "undefined" &&
      !window.location.pathname.includes("/auth/")
    ) {
      localStorage.removeItem("token");
      localStorage.removeItem("user");
      window.location.href = "/auth/login";
    }
    return Promise.reject(error);
  }
);

// ===== Auth =====
export const authApi = {
  login: (email: string, password: string) =>
    api.post("/auth/login", { email, password }),
  register: (data: object) => api.post("/auth/register", data),
  me: () => api.get("/auth/me"),
  listUsers: () => api.get("/auth/users"),
};

// ===== Candidates =====
export const candidatesApi = {
  list: (params?: object) => api.get("/candidates", { params }),
  get: (id: number) => api.get(`/candidates/${id}`),
  uploadResume: (formData: FormData) =>
    api.post("/candidates/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    }),
  updateStatus: (id: number, status: string, notes?: string) =>
    api.patch(`/candidates/${id}/status`, { status, notes }),
  screen: (candidateId: number, jobId: number) =>
    api.post(`/candidates/${candidateId}/screen`, null, { params: { job_id: jobId } }),
  getHistory: (id: number) => api.get(`/candidates/${id}/history`),
  updateSchedulingPreferences: (id: number, preferences: object) =>
    api.patch(`/candidates/${id}/scheduling-preferences`, preferences),
  delete: (id: number) => api.delete(`/candidates/${id}`),
};

// ===== Jobs =====
export const jobsApi = {
  list: (params?: object) => api.get("/jobs", { params }),
  get: (id: number) => api.get(`/jobs/${id}`),
  create: (data: object) => api.post("/jobs", data),
  update: (id: number, data: object) => api.patch(`/jobs/${id}`, data),
};

// ===== Interviews =====
export const interviewsApi = {
  list: (params?: object) => api.get("/interviews", { params }),
  schedule: (data: object) => api.post("/interviews/schedule", data),
  getBrief: (id: number) => api.get(`/interviews/${id}/brief`),
  submitFeedback: (id: number, data: object) =>
    api.post(`/interviews/${id}/feedback`, data),
};

// ===== AI Agents =====
export const agentsApi = {
  copilot: (query: string, history?: object[]) =>
    api.post("/agents/copilot", { query, conversation_history: history || [] }),
  sendEmail: (data: object) => api.post("/agents/email/send", data),
  getIntelligence: (candidateId: number) =>
    api.get(`/agents/intelligence/${candidateId}`),
  regenerateSummary: (candidateId: number) =>
    api.post(`/agents/summarize/${candidateId}`),
};

// ===== Recruiter Pipeline =====
export const recruiterApi = {
  pipeline: () => api.get("/recruiter/pipeline"),
  recruiters: () => api.get("/recruiter/recruiters"),
  scheduleInterview: (data: {
    application_id: number;
    interview_date: string;
    interview_time: string;
    interview_mode: string;
    interview_link?: string;
    notes?: string;
  }) => api.post("/recruiter/schedule-interview", data),
  submitFeedback: (data: {
    application_id: number;
    technical_rating: number;
    communication_rating: number;
    problem_solving_rating: number;
    overall_recommendation: string;
    interview_notes: string;
  }) => api.post("/recruiter/feedback", data),
  decision: (data: { application_id: number; decision: string; notes?: string }) =>
    api.post("/recruiter/decision", data),
};

// ===== HR Pipeline =====
export const hrPipelineApi = {
  pipeline: () => api.get("/hr/pipeline"),
  forwardToRecruiter: (data: {
    candidate_id: number;
    recruiter_id?: number;
    job_title?: string;
    notes?: string;
  }) => api.post("/hr/forward-to-recruiter", data),
  finalDecision: (data: { application_id: number; decision: string; notes?: string }) =>
    api.post("/hr/final-decision", data),
  advanceRound: (data: { application_id: number; round: number; custom_message?: string }) =>
    api.post("/hr/advance-round", data),
};

// ===== Admin =====
export const adminApi = {
  pipeline: () => api.get("/admin/pipeline"),
};

// ===== Gmail =====
export const gmailApi = {
  status: () => api.get("/gmail/status"),
  pollInbox: () => api.post("/gmail/poll-inbox"),
  // Manual HR inbox review
  inbox: () => api.get("/gmail/inbox"),
  acceptEmail: (message_id: string) => api.post("/gmail/inbox/accept", { message_id }),
  dismissEmail: (message_id: string) => api.post("/gmail/inbox/dismiss", { message_id }),
  forwardToRecruiter: (data: { candidate_id: number; job_title?: string; notes?: string }) =>
    api.post("/gmail/forward-to-recruiter", data),
  sendEmail: (data: {
    candidate_id: number;
    email_type: string;
    job_title?: string;
    interview_time?: string;
    interview_format?: string;
    meeting_link?: string;
    duration?: number;
    custom_subject?: string;
    custom_context?: string;
  }) => api.post("/gmail/send", data),
};

// ===== Dashboard =====
export const dashboardApi = {
  stats: () => api.get("/dashboard/stats"),
  pipeline: () => api.get("/dashboard/pipeline"),
  upcomingInterviews: () => api.get("/dashboard/interviews/upcoming"),
  auditLogs: (limit?: number) =>
    api.get("/dashboard/audit-logs", { params: { limit } }),
};
