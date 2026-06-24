import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatDate(date: string | null | undefined): string {
  if (!date) return "—";
  return new Date(date).toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

export function formatDateTime(date: string | null | undefined): string {
  if (!date) return "—";
  return new Date(date).toLocaleString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function getMatchScoreColor(score: number | null | undefined): string {
  if (!score) return "text-gray-400";
  if (score >= 80) return "text-green-600";
  if (score >= 60) return "text-yellow-600";
  return "text-red-500";
}

export function getMatchScoreBg(score: number | null | undefined): string {
  if (!score) return "bg-gray-100 text-gray-600";
  if (score >= 80) return "bg-green-100 text-green-800";
  if (score >= 60) return "bg-yellow-100 text-yellow-800";
  return "bg-red-100 text-red-700";
}

export function getStatusColor(status: string): string {
  const map: Record<string, string> = {
    applied: "bg-blue-100 text-blue-800",
    screening: "bg-purple-100 text-purple-800",
    shortlisted: "bg-indigo-100 text-indigo-800",
    interview_scheduled: "bg-cyan-100 text-cyan-800",
    interviewed: "bg-teal-100 text-teal-800",
    offer_sent: "bg-orange-100 text-orange-800",
    hired: "bg-green-100 text-green-800",
    rejected: "bg-red-100 text-red-800",
    withdrawn: "bg-gray-100 text-gray-800",
    open: "bg-green-100 text-green-800",
    closed: "bg-gray-100 text-gray-800",
    scheduled: "bg-blue-100 text-blue-800",
    completed: "bg-green-100 text-green-800",
    cancelled: "bg-red-100 text-red-800",
  };
  return map[status] || "bg-gray-100 text-gray-800";
}

export function truncate(str: string, maxLength: number = 100): string {
  if (!str) return "";
  return str.length > maxLength ? str.slice(0, maxLength) + "..." : str;
}

export function getDepartmentColor(department: string): string {
  const map: Record<string, string> = {
    "Backend Engineering": "bg-blue-100 text-blue-800",
    "Frontend Engineering": "bg-pink-100 text-pink-800",
    "AI/ML": "bg-purple-100 text-purple-800",
    "Data Science": "bg-cyan-100 text-cyan-800",
    DevOps: "bg-orange-100 text-orange-800",
    Product: "bg-yellow-100 text-yellow-800",
    QA: "bg-teal-100 text-teal-800",
    Unknown: "bg-gray-100 text-gray-800",
  };
  return map[department] || "bg-gray-100 text-gray-800";
}
