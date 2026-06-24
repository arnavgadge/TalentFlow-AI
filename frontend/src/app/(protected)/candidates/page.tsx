"use client";

import { useEffect, useState, useRef } from "react";
import Link from "next/link";
import { candidatesApi } from "@/lib/api";
import { useAuthStore } from "@/lib/store";
import { Header } from "@/components/layout/Header";
import { Card, CardContent } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Select } from "@/components/ui/Select";
import { getStatusColor, getDepartmentColor, getMatchScoreBg, truncate } from "@/lib/utils";
import type { Candidate } from "@/types";
import { Upload, Search, RefreshCw, ChevronRight, Trash2, X, AlertTriangle } from "lucide-react";
import { ResumeUploadModal } from "./ResumeUploadModal";

const DEPARTMENT_OPTIONS = [
  { value: "", label: "All Departments" },
  { value: "Backend Engineering", label: "Backend Engineering" },
  { value: "Frontend Engineering", label: "Frontend Engineering" },
  { value: "AI/ML", label: "AI/ML" },
  { value: "Data Science", label: "Data Science" },
  { value: "DevOps", label: "DevOps" },
  { value: "Product", label: "Product" },
  { value: "QA", label: "QA" },
];

const STATUS_OPTIONS = [
  { value: "", label: "All Statuses" },
  { value: "applied", label: "Applied" },
  { value: "screening", label: "Screening" },
  { value: "shortlisted", label: "Shortlisted" },
  { value: "interview_scheduled", label: "Interview Scheduled" },
  { value: "interviewed", label: "Interviewed" },
  { value: "offer_sent", label: "Offer Sent" },
  { value: "hired", label: "Hired" },
  { value: "rejected", label: "Rejected" },
];

export default function CandidatesPage() {
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [department, setDepartment] = useState("");
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(true);
  const [showUpload, setShowUpload] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState<Candidate | null>(null);
  const [deleting, setDeleting] = useState(false);
  const { user } = useAuthStore();
  const canDelete = user?.role === "hr" || user?.role === "admin";

  useEffect(() => { fetchCandidates(); }, [page, department, status]);

  async function fetchCandidates() {
    setLoading(true);
    try {
      const res = await candidatesApi.list({ page, page_size: 20, search: search || undefined, department: department || undefined, status: status || undefined });
      setCandidates(res.data.candidates);
      setTotal(res.data.total);
    } finally { setLoading(false); }
  }

  async function handleDelete() {
    if (!confirmDelete) return;
    setDeleting(true);
    try {
      await candidatesApi.delete(confirmDelete.id);
      setConfirmDelete(null);
      fetchCandidates();
    } finally {
      setDeleting(false);
    }
  }

  return (
    <div>
      <Header title="Candidates" subtitle={`${total} total candidates`} />
      <div className="p-6 space-y-4">
        {/* Controls */}
        <div className="flex items-center gap-3 flex-wrap">
          <div className="flex-1 min-w-[200px]">
            <Input
              placeholder="Search by name or email..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && fetchCandidates()}
            />
          </div>
          <Select options={DEPARTMENT_OPTIONS} value={department} onChange={(e) => setDepartment(e.target.value)} />
          <Select options={STATUS_OPTIONS} value={status} onChange={(e) => setStatus(e.target.value)} />
          <Button variant="outline" onClick={fetchCandidates}><Search className="w-4 h-4" /> Search</Button>
          <Button onClick={() => setShowUpload(true)}><Upload className="w-4 h-4" /> Upload Resume</Button>
        </div>

        {/* Table */}
        <Card>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-100 bg-gray-50">
                  <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wider">Candidate</th>
                  <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wider">Department</th>
                  <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wider">Status</th>
                  <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wider">Match</th>
                  <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wider">Skills</th>
                  <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wider">Exp.</th>
                  <th className="px-4 py-3"></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {loading ? (
                  Array.from({ length: 8 }).map((_, i) => (
                    <tr key={i}>
                      {Array.from({ length: 7 }).map((_, j) => (
                        <td key={j} className="px-4 py-3">
                          <div className="h-4 bg-gray-100 rounded animate-pulse" />
                        </td>
                      ))}
                    </tr>
                  ))
                ) : candidates.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="px-4 py-12 text-center text-gray-400">
                      No candidates found. Upload a resume to get started.
                    </td>
                  </tr>
                ) : (
                  candidates.map((c) => (
                    <tr key={c.id} className="hover:bg-gray-50 transition-colors">
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-3">
                          <div className="w-8 h-8 rounded-full bg-brand-100 flex items-center justify-center text-brand-700 font-semibold text-xs flex-shrink-0">
                            {(c.name || `${c.first_name} ${c.last_name}`)[0]}
                          </div>
                          <div>
                            <p className="font-medium text-gray-900">{c.name || `${c.first_name} ${c.last_name}`}</p>
                            <p className="text-xs text-gray-400">{c.email}</p>
                          </div>
                          {c.is_reapplicant && (
                            <Badge className="bg-purple-100 text-purple-700 text-xs flex items-center gap-1">
                              <RefreshCw className="w-2.5 h-2.5" /> Reapplicant
                            </Badge>
                          )}
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        <Badge className={getDepartmentColor(c.department || "Unknown")}>
                          {c.department || "Unknown"}
                        </Badge>
                      </td>
                      <td className="px-4 py-3">
                        <Badge className={getStatusColor(c.status)}>
                          {c.status.replace(/_/g, " ")}
                        </Badge>
                      </td>
                      <td className="px-4 py-3">
                        {c.match_score != null ? (
                          <Badge className={getMatchScoreBg(c.match_score)}>
                            {c.match_score.toFixed(0)}%
                          </Badge>
                        ) : (
                          <span className="text-gray-400 text-xs">—</span>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex flex-wrap gap-1">
                          {(c.skills || []).slice(0, 3).map((s) => (
                            <Badge key={s} className="bg-gray-100 text-gray-700 text-xs">{s}</Badge>
                          ))}
                          {(c.skills || []).length > 3 && (
                            <Badge className="bg-gray-100 text-gray-500 text-xs">+{c.skills.length - 3}</Badge>
                          )}
                        </div>
                      </td>
                      <td className="px-4 py-3 text-gray-600 text-xs">
                        {c.experience_years ? `${c.experience_years}y` : "—"}
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-1">
                          {canDelete && (
                            <button
                              onClick={() => setConfirmDelete(c)}
                              className="p-1 text-gray-300 hover:text-red-500 transition-colors rounded"
                              title="Delete candidate"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          )}
                          <Link href={`/candidates/${c.id}`} className="p-1 text-brand-600 hover:text-brand-700">
                            <ChevronRight className="w-4 h-4" />
                          </Link>
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          {total > 20 && (
            <div className="px-4 py-3 border-t border-gray-100 flex items-center justify-between">
              <p className="text-xs text-gray-500">Showing {(page - 1) * 20 + 1}–{Math.min(page * 20, total)} of {total}</p>
              <div className="flex gap-2">
                <Button size="sm" variant="outline" disabled={page === 1} onClick={() => setPage(p => p - 1)}>Previous</Button>
                <Button size="sm" variant="outline" disabled={page * 20 >= total} onClick={() => setPage(p => p + 1)}>Next</Button>
              </div>
            </div>
          )}
        </Card>
      </div>

      {showUpload && <ResumeUploadModal onClose={() => setShowUpload(false)} onSuccess={fetchCandidates} />}

      {/* Delete confirmation modal */}
      {confirmDelete && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-xl w-full max-w-sm">
            <div className="p-6">
              <div className="flex items-center gap-3 mb-4">
                <div className="w-10 h-10 rounded-full bg-red-100 flex items-center justify-center flex-shrink-0">
                  <AlertTriangle className="w-5 h-5 text-red-600" />
                </div>
                <div>
                  <h2 className="text-base font-semibold text-gray-900">Delete Candidate</h2>
                  <p className="text-xs text-gray-500 mt-0.5">This action cannot be undone</p>
                </div>
              </div>
              <p className="text-sm text-gray-700">
                Are you sure you want to permanently delete{" "}
                <span className="font-semibold">
                  {confirmDelete.name || `${confirmDelete.first_name} ${confirmDelete.last_name}`}
                </span>
                ? All their applications, interviews, and resume data will also be removed.
              </p>
            </div>
            <div className="px-6 pb-6 flex gap-3">
              <Button
                variant="outline"
                className="flex-1"
                onClick={() => setConfirmDelete(null)}
                disabled={deleting}
              >
                Cancel
              </Button>
              <Button
                className="flex-1 bg-red-600 hover:bg-red-700 border-red-600"
                loading={deleting}
                onClick={handleDelete}
              >
                <Trash2 className="w-3.5 h-3.5 mr-1.5" /> Delete
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
