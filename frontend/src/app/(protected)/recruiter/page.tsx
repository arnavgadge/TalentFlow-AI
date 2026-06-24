"use client";

import { useEffect, useState, useCallback } from "react";
import { recruiterApi } from "@/lib/api";
import { Header } from "@/components/layout/Header";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import {
  Users, Calendar, ClipboardList, CheckCircle2, Star,
  Clock, Video, MapPin, Loader2, ChevronDown, ChevronUp,
  ThumbsUp, ThumbsDown, Mail,
} from "lucide-react";

type PipelineEntry = {
  application_id: number;
  candidate_id: number;
  name: string;
  email: string;
  skills: string[];
  experience_years: number;
  department: string;
  match_score: number | null;
  ai_summary: string | null;
  status: string;
  current_round: number;
  interview_date: string | null;
  interview_time: string | null;
  interview_mode: string | null;
  interview_link: string | null;
  technical_rating: number | null;
  communication_rating: number | null;
  problem_solving_rating: number | null;
  overall_recommendation: string | null;
  interview_notes: string | null;
  recruiter_decision: string | null;
};

type Pipeline = {
  assigned: PipelineEntry[];
  scheduled: PipelineEntry[];
  feedback_pending: PipelineEntry[];
  completed: PipelineEntry[];
};

const TABS = [
  { key: "assigned", label: "Assigned", icon: Users },
  { key: "scheduled", label: "Scheduled", icon: Calendar },
  { key: "feedback_pending", label: "Feedback Pending", icon: ClipboardList },
  { key: "completed", label: "Completed", icon: CheckCircle2 },
] as const;

type TabKey = typeof TABS[number]["key"];

const RECOMMENDATION_LABELS: Record<string, { label: string; color: string }> = {
  strongly_recommend: { label: "Strongly Recommend", color: "bg-green-100 text-green-800" },
  recommend: { label: "Recommend", color: "bg-blue-100 text-blue-800" },
  neutral: { label: "Neutral", color: "bg-gray-100 text-gray-700" },
  reject: { label: "Reject", color: "bg-red-100 text-red-800" },
};

function RatingBar({ label, value }: { label: string; value: number | null }) {
  if (value === null) return null;
  return (
    <div className="flex items-center gap-3">
      <span className="text-xs text-gray-500 w-36 flex-shrink-0">{label}</span>
      <div className="flex-1 bg-gray-100 rounded-full h-2">
        <div
          className="bg-brand-500 h-2 rounded-full"
          style={{ width: `${(value / 10) * 100}%` }}
        />
      </div>
      <span className="text-xs font-semibold text-gray-700 w-8 text-right">{value}/10</span>
    </div>
  );
}

function ScheduleModal({
  entry,
  onClose,
  onDone,
}: {
  entry: PipelineEntry;
  onClose: () => void;
  onDone: () => void;
}) {
  const [date, setDate] = useState("");
  const [time, setTime] = useState("10:00 AM");
  const [mode, setMode] = useState("online");
  const [link, setLink] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function submit() {
    if (!date || !time) { setError("Date and time are required"); return; }
    setLoading(true);
    try {
      await recruiterApi.scheduleInterview({
        application_id: entry.application_id,
        interview_date: date,
        interview_time: time,
        interview_mode: mode,
        interview_link: link || undefined,
      });
      onDone();
    } catch {
      setError("Failed to schedule interview");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl w-full max-w-md shadow-2xl">
        <div className="p-6 border-b border-gray-100">
          <h2 className="text-lg font-bold text-gray-900">Schedule Interview</h2>
          <p className="text-sm text-gray-500 mt-0.5">{entry.name}</p>
        </div>
        <div className="p-6 space-y-4">
          <div>
            <label className="block text-xs font-medium text-gray-700 mb-1">Interview Date</label>
            <input
              type="date"
              value={date}
              onChange={e => setDate(e.target.value)}
              className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-700 mb-1">Interview Time</label>
            <input
              type="text"
              placeholder="e.g. 10:00 AM"
              value={time}
              onChange={e => setTime(e.target.value)}
              className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-700 mb-1">Mode</label>
            <div className="flex gap-3">
              {["online", "offline"].map(m => (
                <button
                  key={m}
                  onClick={() => setMode(m)}
                  className={`flex-1 py-2 rounded-lg text-sm font-medium border transition-colors ${
                    mode === m
                      ? "bg-brand-600 text-white border-brand-600"
                      : "border-gray-200 text-gray-600 hover:bg-gray-50"
                  }`}
                >
                  {m === "online" ? "Online" : "Offline / In-person"}
                </button>
              ))}
            </div>
          </div>
          {mode === "online" && (
            <div>
              <label className="block text-xs font-medium text-gray-700 mb-1">Meeting Link (optional)</label>
              <input
                type="url"
                placeholder="https://meet.google.com/..."
                value={link}
                onChange={e => setLink(e.target.value)}
                className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
            </div>
          )}
          {error && <p className="text-xs text-red-600">{error}</p>}
        </div>
        <div className="p-6 pt-0 flex gap-3">
          <Button variant="outline" onClick={onClose} className="flex-1">Cancel</Button>
          <Button onClick={submit} loading={loading} className="flex-1">
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : "Schedule & Notify Candidate"}
          </Button>
        </div>
      </div>
    </div>
  );
}

function FeedbackModal({
  entry,
  onClose,
  onDone,
}: {
  entry: PipelineEntry;
  onClose: () => void;
  onDone: () => void;
}) {
  const [technical, setTechnical] = useState(7);
  const [communication, setCommunication] = useState(7);
  const [problemSolving, setProblemSolving] = useState(7);
  const [recommendation, setRecommendation] = useState("recommend");
  const [notes, setNotes] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit() {
    setLoading(true);
    try {
      await recruiterApi.submitFeedback({
        application_id: entry.application_id,
        technical_rating: technical,
        communication_rating: communication,
        problem_solving_rating: problemSolving,
        overall_recommendation: recommendation,
        interview_notes: notes,
      });
      onDone();
    } finally {
      setLoading(false);
    }
  }

  const Slider = ({ label, value, onChange }: { label: string; value: number; onChange: (v: number) => void }) => (
    <div className="space-y-1">
      <div className="flex justify-between items-center">
        <label className="text-xs font-medium text-gray-700">{label}</label>
        <span className="text-sm font-bold text-brand-600">{value}/10</span>
      </div>
      <input
        type="range" min={1} max={10} value={value}
        onChange={e => onChange(Number(e.target.value))}
        className="w-full accent-brand-600"
      />
    </div>
  );

  return (
    <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl w-full max-w-lg shadow-2xl max-h-[90vh] overflow-y-auto">
        <div className="p-6 border-b border-gray-100">
          <h2 className="text-lg font-bold text-gray-900">Interview Feedback</h2>
          <p className="text-sm text-gray-500 mt-0.5">{entry.name}</p>
        </div>
        <div className="p-6 space-y-5">
          <Slider label="Technical Skills" value={technical} onChange={setTechnical} />
          <Slider label="Communication Skills" value={communication} onChange={setCommunication} />
          <Slider label="Problem Solving" value={problemSolving} onChange={setProblemSolving} />

          <div>
            <label className="block text-xs font-medium text-gray-700 mb-2">Overall Recommendation</label>
            <div className="grid grid-cols-2 gap-2">
              {Object.entries(RECOMMENDATION_LABELS).map(([key, { label }]) => (
                <button
                  key={key}
                  onClick={() => setRecommendation(key)}
                  className={`py-2 px-3 rounded-lg text-xs font-medium border transition-colors ${
                    recommendation === key
                      ? "bg-brand-600 text-white border-brand-600"
                      : "border-gray-200 text-gray-600 hover:bg-gray-50"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-gray-700 mb-1">Interview Notes</label>
            <textarea
              rows={4}
              placeholder="Strong Python fundamentals. Good understanding of APIs..."
              value={notes}
              onChange={e => setNotes(e.target.value)}
              className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 resize-none"
            />
          </div>
        </div>
        <div className="p-6 pt-0 flex gap-3">
          <Button variant="outline" onClick={onClose} className="flex-1">Cancel</Button>
          <Button onClick={submit} loading={loading} className="flex-1">Submit Feedback</Button>
        </div>
      </div>
    </div>
  );
}

function CandidateCard({
  entry,
  onRefresh,
}: {
  entry: PipelineEntry;
  onRefresh: () => void;
}) {
  const [expanded, setExpanded] = useState(false);
  const [showSchedule, setShowSchedule] = useState(false);
  const [showFeedback, setShowFeedback] = useState(false);
  const [deciding, setDeciding] = useState(false);

  async function makeDecision(decision: "proceed" | "reject") {
    setDeciding(true);
    try {
      await recruiterApi.decision({ application_id: entry.application_id, decision });
      onRefresh();
    } finally {
      setDeciding(false);
    }
  }

  const recLabel = entry.overall_recommendation
    ? RECOMMENDATION_LABELS[entry.overall_recommendation]
    : null;

  return (
    <>
      <Card className="overflow-hidden">
        <CardContent className="p-0">
          <div className="p-5">
            <div className="flex items-start justify-between gap-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-full bg-brand-100 flex items-center justify-center text-brand-700 font-bold text-sm flex-shrink-0">
                  {entry.name[0]}
                </div>
                <div>
                  <p className="font-semibold text-gray-900">{entry.name}</p>
                  <p className="text-xs text-gray-500">{entry.email}</p>
                </div>
              </div>
              <div className="flex flex-col items-end gap-1.5 flex-shrink-0">
                {entry.match_score && (
                  <div className="flex items-center gap-1 bg-yellow-50 text-yellow-700 text-xs font-semibold px-2 py-1 rounded-lg">
                    <Star className="w-3 h-3" />
                    {entry.match_score.toFixed(0)}%
                  </div>
                )}
                <Badge className="bg-purple-100 text-purple-800 text-xs">{entry.department}</Badge>
                <span className={`text-xs font-semibold px-2 py-0.5 rounded-full ${
                  (entry.current_round || 1) === 1
                    ? "bg-blue-100 text-blue-800"
                    : (entry.current_round || 1) === 2
                      ? "bg-orange-100 text-orange-800"
                      : "bg-purple-100 text-purple-800"
                }`}>
                  {(entry.current_round || 1) === 1 ? "Round 1" : (entry.current_round || 1) === 2 ? "Round 2" : "HR Round"}
                </span>
              </div>
            </div>

            {entry.ai_summary && (
              <p className="text-xs text-gray-600 mt-3 leading-relaxed line-clamp-2">{entry.ai_summary}</p>
            )}

            <div className="flex flex-wrap gap-1.5 mt-3">
              {entry.skills.slice(0, 6).map(s => (
                <span key={s} className="bg-gray-100 text-gray-700 text-xs px-2 py-0.5 rounded-md">{s}</span>
              ))}
              {entry.skills.length > 6 && (
                <span className="text-xs text-gray-400">+{entry.skills.length - 6}</span>
              )}
            </div>

            {/* Interview info */}
            {entry.interview_date && (
              <div className="mt-3 flex flex-wrap gap-3">
                <div className="flex items-center gap-1.5 text-xs text-gray-600">
                  <Calendar className="w-3.5 h-3.5 text-gray-400" />
                  {entry.interview_date} at {entry.interview_time}
                </div>
                <div className="flex items-center gap-1.5 text-xs text-gray-600">
                  {entry.interview_mode === "online"
                    ? <Video className="w-3.5 h-3.5 text-gray-400" />
                    : <MapPin className="w-3.5 h-3.5 text-gray-400" />}
                  {entry.interview_mode === "online" ? "Online" : "In-person"}
                </div>
                {entry.interview_link && (
                  <a href={entry.interview_link} target="_blank" rel="noopener noreferrer"
                    className="text-xs text-brand-600 hover:underline">Join Meeting</a>
                )}
              </div>
            )}

            {/* Feedback summary */}
            {entry.technical_rating !== null && (
              <div className="mt-3 p-3 bg-gray-50 rounded-lg space-y-2">
                <RatingBar label="Technical Skills" value={entry.technical_rating} />
                <RatingBar label="Communication" value={entry.communication_rating} />
                <RatingBar label="Problem Solving" value={entry.problem_solving_rating} />
                {recLabel && (
                  <div className="pt-1">
                    <Badge className={recLabel.color}>{recLabel.label}</Badge>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Actions */}
          <div className="px-5 pb-4 flex flex-wrap gap-2">
            {entry.status === "forwarded_to_recruiter" && (
              <Button size="sm" onClick={() => setShowSchedule(true)}>
                <Calendar className="w-3.5 h-3.5 mr-1.5" /> Schedule Interview
              </Button>
            )}
            {entry.status === "interview_scheduled" && (
              <Button size="sm" onClick={() => setShowFeedback(true)}>
                <ClipboardList className="w-3.5 h-3.5 mr-1.5" /> Submit Feedback
              </Button>
            )}
            {entry.status === "interview_completed" && !entry.recruiter_decision && (
              <div className="flex gap-2">
                <Button size="sm" onClick={() => makeDecision("proceed")} loading={deciding}
                  className="bg-green-600 hover:bg-green-700">
                  <ThumbsUp className="w-3.5 h-3.5 mr-1.5" /> Proceed
                </Button>
                <Button size="sm" variant="outline" onClick={() => makeDecision("reject")} loading={deciding}
                  className="border-red-300 text-red-600 hover:bg-red-50">
                  <ThumbsDown className="w-3.5 h-3.5 mr-1.5" /> Reject
                </Button>
              </div>
            )}
            {entry.status === "recommended" && (
              <Badge className="bg-green-100 text-green-800">
                <CheckCircle2 className="w-3 h-3 mr-1" /> Returned to HR
              </Badge>
            )}
            <button
              onClick={() => setExpanded(e => !e)}
              className="ml-auto text-xs text-gray-400 flex items-center gap-1 hover:text-gray-600"
            >
              {expanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
              {expanded ? "Less" : "More"}
            </button>
          </div>

          {expanded && entry.interview_notes && (
            <div className="px-5 pb-4">
              <p className="text-xs font-medium text-gray-500 mb-1">Interview Notes</p>
              <p className="text-xs text-gray-700 bg-gray-50 rounded-lg p-3 leading-relaxed">
                {entry.interview_notes}
              </p>
            </div>
          )}
        </CardContent>
      </Card>

      {showSchedule && (
        <ScheduleModal
          entry={entry}
          onClose={() => setShowSchedule(false)}
          onDone={() => { setShowSchedule(false); onRefresh(); }}
        />
      )}
      {showFeedback && (
        <FeedbackModal
          entry={entry}
          onClose={() => setShowFeedback(false)}
          onDone={() => { setShowFeedback(false); onRefresh(); }}
        />
      )}
    </>
  );
}

export default function RecruiterPage() {
  const [pipeline, setPipeline] = useState<Pipeline | null>(null);
  const [activeTab, setActiveTab] = useState<TabKey>("assigned");
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await recruiterApi.pipeline();
      setPipeline(res.data);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const counts: Record<TabKey, number> = {
    assigned: pipeline?.assigned.length ?? 0,
    scheduled: pipeline?.scheduled.length ?? 0,
    feedback_pending: pipeline?.feedback_pending.length ?? 0,
    completed: pipeline?.completed.length ?? 0,
  };

  const current = pipeline ? pipeline[activeTab] : [];

  return (
    <div>
      <Header title="Recruiter Pipeline" subtitle="Manage assigned candidates and interviews" />
      <div className="p-6 space-y-6">

        {/* Tabs */}
        <div className="flex gap-1 bg-gray-100 p-1 rounded-xl w-fit">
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
                {tab.label}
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
              <CandidateCard key={entry.application_id} entry={entry} onRefresh={load} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
