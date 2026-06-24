"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";
import { useAuthStore } from "@/lib/store";
import {
  LayoutDashboard, Users, Briefcase, Calendar, Bot,
  LogOut, FileText, ChevronRight, UserCheck,
  ClipboardList, Archive, Inbox,
} from "lucide-react";

const hrItems = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/hr-pipeline", label: "HR Pipeline", icon: UserCheck },
  { href: "/gmail-inbox", label: "Gmail Inbox", icon: Inbox },
  { href: "/candidates", label: "All Candidates", icon: Users },
  { href: "/jobs", label: "Jobs", icon: Briefcase },
  { href: "/interviews", label: "Interviews", icon: Calendar },
  { href: "/copilot", label: "HR Copilot", icon: Bot },
];

const recruiterItems = [
  { href: "/recruiter", label: "My Pipeline", icon: ClipboardList },
  { href: "/candidates", label: "Candidates", icon: Users },
  { href: "/interviews", label: "Interviews", icon: Calendar },
];

const adminItems = [
  { href: "/admin", label: "Candidate History", icon: Archive },
];

const interviewerItems = [
  { href: "/candidates", label: "Candidates", icon: Users },
  { href: "/interviews", label: "My Interviews", icon: Calendar },
];

export function Sidebar() {
  const pathname = usePathname();
  const { user, clearAuth } = useAuthStore();

  const roleLabel: Record<string, string> = {
    admin: "Administrator",
    hr: "HR Manager",
    recruiter: "Recruiter",
    backend_interviewer: "Backend Interviewer",
    frontend_interviewer: "Frontend Interviewer",
  };

  const navItems = (() => {
    switch (user?.role) {
      case "admin": return adminItems;
      case "hr": return hrItems;
      case "recruiter": return recruiterItems;
      default: return interviewerItems;
    }
  })();

  return (
    <aside className="fixed inset-y-0 left-0 w-64 bg-gray-900 text-white flex flex-col z-50">
      {/* Logo */}
      <div className="px-6 py-5 border-b border-gray-800">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-brand-600 flex items-center justify-center">
            <FileText className="w-4 h-4 text-white" />
          </div>
          <div>
            <p className="font-bold text-white text-sm">TalentFlow AI</p>
            <p className="text-gray-400 text-xs">Recruitment Platform</p>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {navItems.map((item) => {
          const Icon = item.icon;
          const active = pathname === item.href || (item.href !== "/" && pathname.startsWith(item.href));
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors",
                active
                  ? "bg-brand-600 text-white"
                  : "text-gray-400 hover:bg-gray-800 hover:text-white"
              )}
            >
              <Icon className="w-4 h-4 flex-shrink-0" />
              {item.label}
              {active && <ChevronRight className="w-3 h-3 ml-auto" />}
            </Link>
          );
        })}
      </nav>

      {/* User info */}
      <div className="px-4 py-4 border-t border-gray-800">
        <div className="flex items-center gap-3 mb-3">
          <div className="w-8 h-8 rounded-full bg-brand-600 flex items-center justify-center text-xs font-semibold text-white flex-shrink-0">
            {user?.full_name?.[0]?.toUpperCase() || "U"}
          </div>
          <div className="min-w-0">
            <p className="text-sm font-medium text-white truncate">{user?.full_name}</p>
            <p className="text-xs text-gray-400">{roleLabel[user?.role || ""] || user?.role}</p>
          </div>
        </div>
        <button
          onClick={clearAuth}
          className="w-full flex items-center gap-2 px-3 py-2 text-sm text-gray-400 hover:text-white hover:bg-gray-800 rounded-lg transition-colors"
        >
          <LogOut className="w-4 h-4" />
          Sign out
        </button>
      </div>
    </aside>
  );
}
