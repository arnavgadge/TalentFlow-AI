"use client";

import { useEffect, useState, useCallback } from "react";
import { adminApi } from "@/lib/api";
import { Header } from "@/components/layout/Header";
import { Card, CardContent } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import {
  CheckCircle2, XCircle, Star, ChevronDown, ChevronUp,
  Users, RefreshCw, Briefcase, MessageSquare,
} from "lucide-react";
import type { FinalizedCandidate } from "@/types";

const RECOMMENDATION_LABELS: Record<string, string> = {
  strongly_recommend: "Strongly Recommend",
  recommend: "Recommend",
  neutral: "Neutral",
  reject: "Reject",
};

const ROUND_LABELS: Record<number, string> = {
  1: "Round 1",
  2: "Round 2",
  3: "HR Round",
};

const ROUND_STYLES: Record<number, string> = {
  1: "bg-blue-100 text-blue-800",
  2: "bg-orange-100 text-orange-800",
  3: "bg-purple-100 text-purple-800",
};

function CandidateCard({ entry, type }: { entry: FinalizedCandidate; type: "accepted" | "rejected" }) {
  const [expanded, setExpanded] = useState(false);

  const avgRating = entry.technical_rating && entry.communication_rating && entry.problem_solving_rating
    ? ((entry.technical_rating + entry.communication_rating + entry.problem_solving_rating) / 3).toFixed(1)
    : null;

  const round = entry.current_round || 1;

  return (
    <Card className="overflow-hidden">
      <CardContent className="p-0">
        <div className="p-5">
          {/* Header */}
          <div className="flex items-start justify-between gap-3">
            <div className="flex items-center gap-3">
              <div className={`w-10 h-10 rounded-full flex items-center justify-center font-bold text-sm flex-shrink-0 ${
                type === "accepted" ? "bg-green-100 text-green-700" : "bg-red-100 text-red-700"
              }`}>
                {entry.name[0]}
              </div>
              <div>
                <div className="flex items-center gap-2 flex-wrap">
                  <p className="font-semibold text-gray-900 text-sm">{entry.name}</p>
                  {entry.is_reapplicant && (
                    <span className="flex items-center gap-1 text-xs bg-purple-100 text-purple-700 px-1.5 py-0.5 rounded-full font-medium">
                      <RefreshCw className="w-2.5 h-2.5" /> Reapplicant
                    </span>
                  )}
                </div>
                <p className="text-xs text-gray-500">{entry.email}</p>
              </div>
            </div>
            <div className="flex flex-col items-end gap-1.5">
              {entry.match_score && (
                <span className="flex items-center gap-1 text-xs font-semibold text-yellow-700 bg-yellow-50 px-2 py-0.5 rounded-lg">
                  <Star className="w-3 h-3" />{entry.match_score.toFixed(0)}%
                </span>
              )}
              <Badge className="bg-purple-100 text-purple-800 text-xs">{entry.department || "Unknown"}</Badge>
              <span className={`text-xs font-semibold px-2 py-0.5 rounded-full ${ROUND_STYLES[round] || "bg-gray-100 text-gray-700"}`}>
                {ROUND_LABELS[round] || `Round ${round}`} completed
              </span>
            </div>
          </div>

          {/* Outcome badge */}
          <div className={`mt-3 inline-flex items-center gap-1.5 text-sm font-semibold px-3 py-1.5 rounded-lg ${
            type === "accepted" ? "bg-green-100 text-green-800" : "bg-red-100 text-red-800"
          }`}>
            {type === "accepted"
              ? <><CheckCircle2 className="w-4 h-4" /> Offer Extended</>
              : <><XCircle className="w-4 h-4" /> Rejected</>}
          </div>

          {/* Already applied notice */}
          {entry.is_reapplicant && (
            <p className="mt-2 text-xs text-purple-700 bg-purple-50 rounded-lg px-3 py-2 leading-relaxed">
              This candidate has previously applied {entry.reapplication_count} time(s). History is available on their profile.
            </p>
          )}

          {entry.ai_summary && (
            <p className="text-xs text-gray-600 mt-3 line-clamp-2 leading-relaxed">{entry.ai_summary}</p>
          )}

          <div className="flex flex-wrap gap-1.5 mt-3">
            {(entry.skills || []).slice(0, 5).map(s => (
              <span key={s} className="bg-gray-100 text-gray-700 text-xs px-2 py-0.5 rounded-md">{s}</span>
            ))}
          </div>

          {/* Recruiter feedback summary */}
          {entry.technical_rating !== null && entry.technical_rating !== undefined && (
            <div className="mt-4 border border-indigo-200 rounded-xl overflow-hidden">
              <div className="bg-indigo-50 px-4 py-2 flex items-center justify-between">
                <p className="text-xs font-bold text-indigo-800 flex items-center gap-1.5">
                  <MessageSquare className="w-3.5 h-3.5" /> Recruiter Feedback
                </p>
                {avgRating && (
                  <span className="text-xs font-bold text-indigo-800 bg-indigo-100 px-2 py-0.5 rounded-full">
                    Avg {avgRating}/10
                  </span>
                )}
              </div>
              <div className="p-3 grid grid-cols-3 gap-2 text-center">
                {([
                  ["Technical", entry.technical_rating],
                  ["Communication", entry.communication_rating],
                  ["Problem Solving", entry.problem_solving_rating],
                ] as [string, number | null | undefined][]).map(([label, val]) => (
                  <div key={label} className="bg-white border border-gray-100 rounded-lg p-2">
                    <p className="text-base font-bold text-gray-900">{val ?? "—"}</p>
                    <p className="text-xs text-gray-500">{label}</p>
                  </div>
                ))}
              </div>
              {entry.overall_recommendation && (
                <div className="px-3 pb-3">
                  <span className="text-xs text-gray-500 mr-2">Recommendation:</span>
                  <Badge className="bg-blue-100 text-blue-800 text-xs">
                    {RECOMMENDATION_LABELS[entry.overall_recommendation] || entry.overall_recommendation}
                  </Badge>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Expand / collapse */}
        <div className="px-5 pb-3 border-t border-gray-50 pt-2">
          <button
            onClick={() => setExpanded(e => !e)}
            className="text-xs text-gray-400 flex items-center gap-1 hover:text-gray-600"
          >
            {expanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
            {expanded ? "Hide details" : "Show details"}
          </button>
        </div>

        {expanded && (
          <div className="px-5 pb-4 border-t border-gray-50 pt-3 space-y-2">
            <p className="text-xs text-gray-500">
              <span className="font-medium">Experience:</span> {entry.experience_years} years
            </p>
            {entry.interview_date && (
              <p className="text-xs text-gray-500">
                <span className="font-medium">Interview:</span> {entry.interview_date} at {entry.interview_time} ({entry.interview_mode})
              </p>
            )}
            {entry.interview_notes && (
              <div>
                <p className="text-xs font-medium text-gray-500 mb-1">Interview Notes</p>
                <p className="text-xs text-gray-700 bg-gray-50 rounded-lg p-2.5 leading-relaxed">
                  {entry.interview_notes}
                </p>
              </div>
            )}
            {entry.recruiter_notes && (
              <p className="text-xs text-gray-500">
                <span className="font-medium">Recruiter Notes:</span> {entry.recruiter_notes}
              </p>
            )}
            {entry.updated_at && (
              <p className="text-xs text-gray-400">
                Decision on: {new Date(entry.updated_at).toLocaleDateString()}
              </p>
            )}
            {entry.location && (
              <p className="text-xs text-gray-500">
                <span className="font-medium">Location:</span> {entry.location}
              </p>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

export default function AdminPage() {
  const [accepted, setAccepted] = useState<FinalizedCandidate[]>([]);
  const [rejected, setRejected] = useState<FinalizedCandidate[]>([]);
  const [activeTab, setActiveTab] = useState<"accepted" | "rejected">("accepted");
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await adminApi.pipeline();
      setAccepted(res.data.accepted);
      setRejected(res.data.rejected);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const current = activeTab === "accepted" ? accepted : rejected;

  return (
    <div>
      <Header
        title="Admin — Candidate History"
        subtitle={`${accepted.length} accepted · ${rejected.length} rejected`}
      />
      <div className="p-6 space-y-6">

        {/* Tabs */}
        <div className="flex gap-1 bg-gray-100 p-1 rounded-xl w-fit">
          <button
            onClick={() => setActiveTab("accepted")}
            className={`flex items-center gap-2 px-5 py-2 rounded-lg text-sm font-medium transition-all ${
              activeTab === "accepted"
                ? "bg-white text-gray-900 shadow-sm"
                : "text-gray-500 hover:text-gray-700"
            }`}
          >
            <CheckCircle2 className="w-4 h-4 text-green-600" />
            Accepted
            {accepted.length > 0 && (
              <span className={`text-xs px-1.5 py-0.5 rounded-full font-semibold ${
                activeTab === "accepted" ? "bg-green-100 text-green-700" : "bg-gray-200 text-gray-600"
              }`}>
                {accepted.length}
              </span>
            )}
          </button>
          <button
            onClick={() => setActiveTab("rejected")}
            className={`flex items-center gap-2 px-5 py-2 rounded-lg text-sm font-medium transition-all ${
              activeTab === "rejected"
                ? "bg-white text-gray-900 shadow-sm"
                : "text-gray-500 hover:text-gray-700"
            }`}
          >
            <XCircle className="w-4 h-4 text-red-500" />
            Rejected
            {rejected.length > 0 && (
              <span className={`text-xs px-1.5 py-0.5 rounded-full font-semibold ${
                activeTab === "rejected" ? "bg-red-100 text-red-700" : "bg-gray-200 text-gray-600"
              }`}>
                {rejected.length}
              </span>
            )}
          </button>
        </div>

        {/* Info panel */}
        <div className="bg-amber-50 border border-amber-200 rounded-xl px-4 py-3 text-xs text-amber-800 leading-relaxed">
          <span className="font-semibold">Admin note:</span> Candidates with a{" "}
          <span className="inline-flex items-center gap-1 bg-purple-100 text-purple-700 px-1.5 py-0.5 rounded-full font-medium">
            <RefreshCw className="w-2.5 h-2.5" /> Reapplicant
          </span>{" "}
          badge have applied before. When a new application is submitted by a returning candidate, a{" "}
          <strong>Reapplicant</strong> notice appears on their profile automatically.
        </div>

        {loading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {[1, 2, 3, 4].map(i => (
              <div key={i} className="h-52 bg-white rounded-xl border border-gray-200 animate-pulse" />
            ))}
          </div>
        ) : current.length === 0 ? (
          <div className="text-center py-20 text-gray-400">
            {activeTab === "accepted"
              ? <CheckCircle2 className="w-10 h-10 mx-auto mb-3 opacity-30 text-green-500" />
              : <XCircle className="w-10 h-10 mx-auto mb-3 opacity-30 text-red-400" />}
            <p className="text-sm font-medium">
              No {activeTab} candidates yet
            </p>
            <p className="text-xs mt-1">
              {activeTab === "accepted"
                ? "Candidates who receive offers will appear here."
                : "Candidates who are rejected will appear here."}
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {current.map(entry => (
              <CandidateCard
                key={entry.application_id}
                entry={entry}
                type={activeTab}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
