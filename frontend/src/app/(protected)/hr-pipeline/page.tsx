"use client";

import { useEffect, useState, useCallback } from "react";
import { hrPipelineApi, recruiterApi } from "@/lib/api";
import { Header } from "@/components/layout/Header";
import { Card, CardContent } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import {
  Users, UserCheck, ArrowLeftRight,
  Star, Loader2, ChevronDown, ChevronUp, Send, XCircle,
  ArrowRight, RefreshCw, MessageSquare, CheckCircle,
} from "lucide-react";

type CandidateEntry = {
  candidate_id: number;
  name: string;
  email: string;
  skills: string[];
  experience_years: number;
  department: string;
  match_score: number | null;
  ai_summary: string | null;
  status: string;
  application_id?: number;
  app_status?: string;
  returned_to_hr?: boolean;
  final_hr_decision?: string | null;
  current_round?: number;
  technical_rating?: number | null;
  communication_rating?: number | null;
  problem_solving_rating?: number | null;
  overall_recommendation?: string | null;
  interview_notes?: string | null;
  recruiter_decision?: string | null;
  recruiter_notes?: string | null;
  interview_date?: string | null;
  interview_time?: string | null;
  interview_mode?: string | null;
  assigned_recruiter_id?: number | null;
  is_reapplicant?: boolean;
  reapplication_count?: number;
};

type HRPipeline = {
  new_applications: CandidateEntry[];
  forwarded: CandidateEntry[];
  received_from_recruiter: CandidateEntry[];
};

const TABS = [
  { key: "new_applications", label: "New Applications", icon: Users },
  { key: "forwarded", label: "Forwarded to Recruiter", icon: ArrowLeftRight },
  { key: "received_from_recruiter", label: "Received from Recruiter", icon: UserCheck },
] as const;

type TabKey = typeof TABS[number]["key"];

const RECOMMENDATION_COLORS: Record<string, string> = {
  strongly_recommend: "bg-green-100 text-green-800",
  recommend: "bg-blue-100 text-blue-800",
  neutral: "bg-gray-100 text-gray-700",
  reject: "bg-red-100 text-red-800",
};
const RECOMMENDATION_LABELS: Record<string, string> = {
  strongly_recommend: "Strongly Recommend",
  recommend: "Recommend",
  neutral: "Neutral",
  reject: "Reject",
};

const ROUND_STYLES: Record<number, string> = {
  1: "bg-blue-100 text-blue-800",
  2: "bg-orange-100 text-orange-800",
  3: "bg-purple-100 text-purple-800",
};
const ROUND_LABELS: Record<number, string> = {
  1: "Round 1",
  2: "Round 2",
  3: "HR Round",
};

function RoundBadge({ round }: { round: number }) {
  return (
    <span className={`text-xs font-semibold px-2 py-0.5 rounded-full ${ROUND_STYLES[round] || "bg-gray-100 text-gray-700"}`}>
      {ROUND_LABELS[round] || `Round ${round}`}
    </span>
  );
}

function ForwardModal({
  entry,
  recruiters,
  onClose,
  onDone,
}: {
  entry: CandidateEntry;
  recruiters: { id: number; name: string }[];
  onClose: () => void;
  onDone: () => void;
}) {
  const [recruiterId, setRecruiterId] = useState<number | "">(recruiters[0]?.id ?? "");
  const [notes, setNotes] = useState("");
  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState("");

  async function submit() {
    setLoading(true);
    try {
      const res = await hrPipelineApi.forwardToRecruiter({
        candidate_id: entry.candidate_id,
        recruiter_id: recruiterId || undefined,
        notes: notes || undefined,
      });
      setMsg(`Forwarded to ${res.data.assigned_to}`);
      setTimeout(() => { onDone(); }, 1200);
    } catch {
      setMsg("Failed to forward");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl w-full max-w-md shadow-2xl">
        <div className="p-6 border-b border-gray-100">
          <h2 className="text-lg font-bold text-gray-900">Forward to Recruiter</h2>
          <p className="text-sm text-gray-500">{entry.name}</p>
        </div>
        <div className="p-6 space-y-4">
          <div>
            <label className="block text-xs font-medium text-gray-700 mb-1">Assign Recruiter</label>
            <select
              value={recruiterId}
              onChange={e => setRecruiterId(Number(e.target.value))}
              className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
            >
              {recruiters.map(r => (
                <option key={r.id} value={r.id}>{r.name}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-700 mb-1">Notes for Recruiter</label>
            <textarea
              rows={3}
              placeholder="Strong Python skills, good culture fit..."
              value={notes}
              onChange={e => setNotes(e.target.value)}
              className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 resize-none"
            />
          </div>
          {msg && <p className="text-xs text-green-600 font-medium">{msg}</p>}
        </div>
        <div className="p-6 pt-0 flex gap-3">
          <Button variant="outline" onClick={onClose} className="flex-1">Cancel</Button>
          <Button onClick={submit} loading={loading} className="flex-1">
            <Send className="w-3.5 h-3.5 mr-1.5" /> Forward
          </Button>
        </div>
      </div>
    </div>
  );
}

function AdvanceRoundModal({
  entry,
  round,
  onClose,
  onDone,
}: {
  entry: CandidateEntry;
  round: 2 | 3;
  onClose: () => void;
  onDone: () => void;
}) {
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState("");

  const roundLabel = ROUND_LABELS[round];

  async function submit() {
    if (!entry.application_id) return;
    setLoading(true);
    try {
      await hrPipelineApi.advanceRound({
        application_id: entry.application_id,
        round,
        custom_message: message || undefined,
      });
      setMsg(`Candidate advanced to ${roundLabel}. Email sent.`);
      setTimeout(() => { onDone(); }, 1400);
    } catch {
      setMsg("Failed to advance round");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl w-full max-w-md shadow-2xl">
        <div className="p-6 border-b border-gray-100">
          <h2 className="text-lg font-bold text-gray-900">Advance to {roundLabel}</h2>
          <p className="text-sm text-gray-500">{entry.name}</p>
        </div>
        <div className="p-6 space-y-4">
          <p className="text-xs text-gray-600 bg-blue-50 rounded-lg p-3 leading-relaxed">
            {round === 2
              ? "This will send the candidate back to the recruiter for a second interview round. An email will be sent to the candidate notifying them."
              : "This will move the candidate to the HR Round stage. An email will be sent to the candidate notifying them of this advancement."}
          </p>
          <div>
            <label className="block text-xs font-medium text-gray-700 mb-1">
              Custom message to candidate <span className="text-gray-400">(optional)</span>
            </label>
            <textarea
              rows={4}
              placeholder={`We are pleased to inform you that you are advancing to ${roundLabel}...`}
              value={message}
              onChange={e => setMessage(e.target.value)}
              className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 resize-none"
            />
          </div>
          {msg && <p className={`text-xs font-medium ${msg.includes("Failed") ? "text-red-600" : "text-green-600"}`}>{msg}</p>}
        </div>
        <div className="p-6 pt-0 flex gap-3">
          <Button variant="outline" onClick={onClose} className="flex-1">Cancel</Button>
          <Button onClick={submit} loading={loading} className="flex-1">
            <ArrowRight className="w-3.5 h-3.5 mr-1.5" /> Advance & Notify
          </Button>
        </div>
      </div>
    </div>
  );
}

function FinalDecisionModal({
  entry,
  decision,
  onClose,
  onDone,
}: {
  entry: CandidateEntry;
  decision: "offer" | "reject";
  onClose: () => void;
  onDone: () => void;
}) {
  const [notes, setNotes] = useState("");
  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState("");

  async function submit() {
    if (!entry.application_id) return;
    setLoading(true);
    try {
      await hrPipelineApi.finalDecision({ application_id: entry.application_id, decision, notes: notes || undefined });
      setMsg(decision === "offer" ? "Offer sent! Candidate moved to Admin." : "Rejection sent. Candidate moved to Admin.");
      setTimeout(() => { onDone(); }, 1400);
    } catch {
      setMsg("Failed to process decision");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl w-full max-w-md shadow-2xl">
        <div className="p-6 border-b border-gray-100">
          <h2 className="text-lg font-bold text-gray-900">
            {decision === "offer" ? "Send Job Offer" : "Reject Candidate"}
          </h2>
          <p className="text-sm text-gray-500">{entry.name}</p>
        </div>
        <div className="p-6 space-y-4">
          <p className="text-xs text-gray-600 bg-gray-50 rounded-lg p-3 leading-relaxed">
            {decision === "offer"
              ? "An offer email will be sent to the candidate. They will be moved to the Admin Accepted section."
              : "A rejection email will be sent to the candidate with your feedback. They will be moved to the Admin Rejected section."}
          </p>
          <div>
            <label className="block text-xs font-medium text-gray-700 mb-1">
              {decision === "offer" ? "Offer details / message" : "Rejection feedback"}{" "}
              <span className="text-gray-400">(optional)</span>
            </label>
            <textarea
              rows={4}
              placeholder={decision === "offer" ? "We are excited to welcome you..." : "Thank you for your time. We appreciated your candidacy..."}
              value={notes}
              onChange={e => setNotes(e.target.value)}
              className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 resize-none"
            />
          </div>
          {msg && <p className={`text-xs font-medium ${msg.includes("Failed") ? "text-red-600" : "text-green-600"}`}>{msg}</p>}
        </div>
        <div className="p-6 pt-0 flex gap-3">
          <Button variant="outline" onClick={onClose} className="flex-1">Cancel</Button>
          <Button
            onClick={submit}
            loading={loading}
            className={`flex-1 ${decision === "offer" ? "bg-green-600 hover:bg-green-700" : "bg-red-600 hover:bg-red-700"}`}
          >
            {decision === "offer" ? (
              <><CheckCircle className="w-3.5 h-3.5 mr-1.5" /> Send Offer</>
            ) : (
              <><XCircle className="w-3.5 h-3.5 mr-1.5" /> Reject & Notify</>
            )}
          </Button>
        </div>
      </div>
    </div>
  );
}

function CandidateCard({
  entry,
  tab,
  recruiters,
  onRefresh,
}: {
  entry: CandidateEntry;
  tab: TabKey;
  recruiters: { id: number; name: string }[];
  onRefresh: () => void;
}) {
  const [expanded, setExpanded] = useState(false);
  const [showForward, setShowForward] = useState(false);
  const [advanceRound, setAdvanceRound] = useState<2 | 3 | null>(null);
  const [finalDecision, setFinalDecision] = useState<"offer" | "reject" | null>(null);

  const recKey = entry.overall_recommendation || "";
  const recLabel = RECOMMENDATION_LABELS[recKey];
  const recColor = RECOMMENDATION_COLORS[recKey] || "bg-gray-100 text-gray-700";
  const round = entry.current_round || 1;

  const avgRating = entry.technical_rating && entry.communication_rating && entry.problem_solving_rating
    ? ((entry.technical_rating + entry.communication_rating + entry.problem_solving_rating) / 3).toFixed(1)
    : null;

  return (
    <>
      <Card className="overflow-hidden">
        <CardContent className="p-0">
          <div className="p-5">
            {/* Header row */}
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-full bg-brand-100 flex items-center justify-center text-brand-700 font-bold text-sm flex-shrink-0">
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
                <Badge className="bg-purple-100 text-purple-800 text-xs">{entry.department}</Badge>
                {tab !== "new_applications" && <RoundBadge round={round} />}
              </div>
            </div>

            {entry.ai_summary && (
              <p className="text-xs text-gray-600 mt-3 line-clamp-2 leading-relaxed">{entry.ai_summary}</p>
            )}

            <div className="flex flex-wrap gap-1.5 mt-3">
              {(entry.skills || []).slice(0, 5).map(s => (
                <span key={s} className="bg-gray-100 text-gray-700 text-xs px-2 py-0.5 rounded-md">{s}</span>
              ))}
            </div>

            {/* ── Recruiter Feedback Column (dedicated section) ── */}
            {tab === "received_from_recruiter" && (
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
                {entry.technical_rating !== null && entry.technical_rating !== undefined ? (
                  <div className="p-4 space-y-3">
                    {/* Rating grid */}
                    <div className="grid grid-cols-3 gap-2 text-center">
                      {([
                        ["Technical", entry.technical_rating],
                        ["Communication", entry.communication_rating],
                        ["Problem Solving", entry.problem_solving_rating],
                      ] as [string, number | null | undefined][]).map(([label, val]) => (
                        <div key={label} className="bg-white border border-gray-100 rounded-lg p-2">
                          <p className="text-lg font-bold text-gray-900">{val ?? "—"}</p>
                          <p className="text-xs text-gray-500">{label}</p>
                        </div>
                      ))}
                    </div>
                    {/* Recommendation */}
                    {recLabel && (
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-gray-500">Recommendation:</span>
                        <Badge className={recColor}>{recLabel}</Badge>
                      </div>
                    )}
                    {/* Recruiter decision */}
                    {entry.recruiter_decision && (
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-gray-500">Recruiter decision:</span>
                        <Badge className={entry.recruiter_decision === "proceed"
                          ? "bg-green-100 text-green-800"
                          : "bg-red-100 text-red-800"}>
                          {entry.recruiter_decision === "proceed" ? "Proceed" : "Reject"}
                        </Badge>
                      </div>
                    )}
                    {/* Interview notes */}
                    {entry.interview_notes && (
                      <div>
                        <p className="text-xs font-medium text-gray-500 mb-1">Interview Notes</p>
                        <p className="text-xs text-gray-700 bg-white border border-gray-100 rounded-lg p-2.5 leading-relaxed">
                          {entry.interview_notes}
                        </p>
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="p-4">
                    <p className="text-xs text-gray-400 italic">No feedback submitted yet.</p>
                  </div>
                )}
              </div>
            )}

            {/* Interview info for forwarded tab */}
            {tab === "forwarded" && entry.interview_date && (
              <div className="mt-3 text-xs text-gray-500 bg-gray-50 rounded-lg px-3 py-2">
                Interview: {entry.interview_date} at {entry.interview_time} ({entry.interview_mode})
              </div>
            )}
          </div>

          {/* Action buttons */}
          <div className="px-5 pb-4 flex flex-wrap gap-2 items-center border-t border-gray-50 pt-3">
            {tab === "new_applications" && (
              <Button size="sm" onClick={() => setShowForward(true)}>
                <Send className="w-3.5 h-3.5 mr-1.5" /> Forward to Recruiter
              </Button>
            )}

            {tab === "received_from_recruiter" && !entry.final_hr_decision && (
              <>
                <Button
                  size="sm"
                  className="bg-orange-500 hover:bg-orange-600 text-white"
                  onClick={() => setAdvanceRound(2)}
                >
                  <ArrowRight className="w-3.5 h-3.5 mr-1" /> Round 2
                </Button>
                <Button
                  size="sm"
                  className="bg-purple-600 hover:bg-purple-700 text-white"
                  onClick={() => setAdvanceRound(3)}
                >
                  <ArrowRight className="w-3.5 h-3.5 mr-1" /> HR Round
                </Button>
                <Button
                  size="sm"
                  className="bg-green-600 hover:bg-green-700"
                  onClick={() => setFinalDecision("offer")}
                >
                  <CheckCircle className="w-3.5 h-3.5 mr-1.5" /> Send Offer
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  className="border-red-300 text-red-600 hover:bg-red-50"
                  onClick={() => setFinalDecision("reject")}
                >
                  <XCircle className="w-3.5 h-3.5 mr-1.5" /> Reject
                </Button>
              </>
            )}

            <button
              onClick={() => setExpanded(e => !e)}
              className="ml-auto text-xs text-gray-400 flex items-center gap-1 hover:text-gray-600"
            >
              {expanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
              {expanded ? "Less" : "Details"}
            </button>
          </div>

          {expanded && (
            <div className="px-5 pb-4 border-t border-gray-50 pt-3 space-y-2">
              <p className="text-xs text-gray-500">
                <span className="font-medium">Experience:</span> {entry.experience_years} years
              </p>
              {entry.is_reapplicant && (
                <p className="text-xs text-purple-600 font-medium">
                  Previously applied {entry.reapplication_count} time(s)
                </p>
              )}
              {entry.recruiter_notes && (
                <p className="text-xs text-gray-500">
                  <span className="font-medium">Recruiter Notes:</span> {entry.recruiter_notes}
                </p>
              )}
            </div>
          )}
        </CardContent>
      </Card>

      {showForward && (
        <ForwardModal
          entry={entry}
          recruiters={recruiters}
          onClose={() => setShowForward(false)}
          onDone={() => { setShowForward(false); onRefresh(); }}
        />
      )}
      {advanceRound !== null && (
        <AdvanceRoundModal
          entry={entry}
          round={advanceRound}
          onClose={() => setAdvanceRound(null)}
          onDone={() => { setAdvanceRound(null); onRefresh(); }}
        />
      )}
      {finalDecision !== null && (
        <FinalDecisionModal
          entry={entry}
          decision={finalDecision}
          onClose={() => setFinalDecision(null)}
          onDone={() => { setFinalDecision(null); onRefresh(); }}
        />
      )}
    </>
  );
}

export default function HRPipelinePage() {
  const [pipeline, setPipeline] = useState<HRPipeline | null>(null);
  const [recruiters, setRecruiters] = useState<{ id: number; name: string }[]>([]);
  const [activeTab, setActiveTab] = useState<TabKey>("new_applications");
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [pRes, rRes] = await Promise.all([
        hrPipelineApi.pipeline(),
        recruiterApi.recruiters(),
      ]);
      setPipeline(pRes.data);
      setRecruiters(rRes.data.map((r: { id: number; name: string }) => ({ id: r.id, name: r.name })));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const counts: Record<TabKey, number> = {
    new_applications: pipeline?.new_applications.length ?? 0,
    forwarded: pipeline?.forwarded.length ?? 0,
    received_from_recruiter: pipeline?.received_from_recruiter.length ?? 0,
  };

  const current = pipeline ? pipeline[activeTab] : [];

  return (
    <div>
      <Header title="HR Pipeline" subtitle="End-to-end candidate workflow management" />
      <div className="p-6 space-y-6">

        <div className="flex flex-wrap gap-1 bg-gray-100 p-1 rounded-xl w-fit">
          {TABS.map(tab => {
            const Icon = tab.icon;
            return (
              <button
                key={tab.key}
                onClick={() => setActiveTab(tab.key)}
                className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                  activeTab === tab.key
                    ? "bg-white text-gray-900 shadow-sm"
                    : "text-gray-500 hover:text-gray-700"
                }`}
              >
                <Icon className="w-4 h-4" />
                <span className="hidden sm:inline">{tab.label}</span>
                {counts[tab.key] > 0 && (
                  <span className={`text-xs px-1.5 py-0.5 rounded-full font-semibold ${
                    activeTab === tab.key ? "bg-brand-100 text-brand-700" : "bg-gray-200 text-gray-600"
                  }`}>
                    {counts[tab.key]}
                  </span>
                )}
              </button>
            );
          })}
        </div>

        {/* Legend for received_from_recruiter tab */}
        {activeTab === "received_from_recruiter" && (
          <div className="flex flex-wrap gap-2 items-center text-xs text-gray-500">
            <span className="font-medium text-gray-700">Actions:</span>
            <span className="bg-orange-100 text-orange-800 px-2 py-0.5 rounded-full font-medium">Round 2</span>
            <span>→ send back to recruiter for 2nd interview</span>
            <span className="ml-2 bg-purple-100 text-purple-800 px-2 py-0.5 rounded-full font-medium">HR Round</span>
            <span>→ advance to final HR stage</span>
            <span className="ml-2 bg-green-100 text-green-800 px-2 py-0.5 rounded-full font-medium">Send Offer</span>
            <span>/ </span>
            <span className="bg-red-100 text-red-800 px-2 py-0.5 rounded-full font-medium">Reject</span>
            <span>→ archived to Admin</span>
          </div>
        )}

        {loading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {[1, 2, 3].map(i => (
              <div key={i} className="h-48 bg-white rounded-xl border border-gray-200 animate-pulse" />
            ))}
          </div>
        ) : current.length === 0 ? (
          <div className="text-center py-20 text-gray-400">
            <Users className="w-10 h-10 mx-auto mb-3 opacity-30" />
            <p className="text-sm font-medium">No candidates in this stage</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {current.map(entry => (
              <CandidateCard
                key={entry.application_id ?? entry.candidate_id}
                entry={entry}
                tab={activeTab}
                recruiters={recruiters}
                onRefresh={load}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
