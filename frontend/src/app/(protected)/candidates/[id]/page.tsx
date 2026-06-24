"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { candidatesApi, agentsApi, jobsApi, gmailApi, hrPipelineApi, recruiterApi } from "@/lib/api";
import { Header } from "@/components/layout/Header";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Select } from "@/components/ui/Select";
import { getStatusColor, getDepartmentColor, getMatchScoreBg, formatDate } from "@/lib/utils";
import type { Candidate, Job } from "@/types";
import {
  Mail, Phone, MapPin, Star, AlertTriangle,
  RefreshCw, Send, Bot, ChevronLeft, Briefcase, GraduationCap, Code,
  Award, Clock, UserCheck, UserX, Calendar, CheckCircle,
} from "lucide-react";

const STATUS_OPTIONS = [
  { value: "applied", label: "Applied" },
  { value: "screening", label: "Screening" },
  { value: "shortlisted", label: "Shortlisted" },
  { value: "interview_scheduled", label: "Interview Scheduled" },
  { value: "interviewed", label: "Interviewed" },
  { value: "offer_sent", label: "Offer Sent" },
  { value: "hired", label: "Hired" },
  { value: "rejected", label: "Rejected" },
];

export default function CandidateDetailPage() {
  const { id } = useParams();
  const router = useRouter();
  const [candidate, setCandidate] = useState<Candidate | null>(null);
  const [loading, setLoading] = useState(true);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [selectedJobId, setSelectedJobId] = useState<string>("");
  const [screening, setScreening] = useState<Record<string, unknown> | null>(null);
  const [screeningLoading, setScreeningLoading] = useState(false);
  const [emailLoading, setEmailLoading] = useState<string | null>(null);
  const [actionMsg, setActionMsg] = useState<string | null>(null);
  const [summaryLoading, setSummaryLoading] = useState(false);
  const [intelLoading, setIntelLoading] = useState(false);
  const [intel, setIntel] = useState<Record<string, unknown> | null>(null);
  const [activeTab, setActiveTab] = useState<"overview" | "experience" | "history" | "intelligence">("overview");
  const [showForwardModal, setShowForwardModal] = useState(false);
  const [recruiters, setRecruiters] = useState<{ id: number; name: string }[]>([]);
  const [forwardRecruiterId, setForwardRecruiterId] = useState<number | "">("");
  const [forwardNotes, setForwardNotes] = useState("");

  useEffect(() => {
    fetchCandidate();
    fetchJobs();
    recruiterApi.recruiters().then(r => {
      setRecruiters(r.data.map((u: { id: number; name: string }) => ({ id: u.id, name: u.name })));
      if (r.data.length > 0) setForwardRecruiterId(r.data[0].id);
    }).catch(() => {});
  }, [id]); // eslint-disable-line react-hooks/exhaustive-deps

  async function fetchCandidate() {
    try {
      const res = await candidatesApi.get(Number(id));
      setCandidate(res.data);
    } finally { setLoading(false); }
  }

  async function fetchJobs() {
    const res = await jobsApi.list({ status: "open" });
    setJobs(res.data.jobs || []);
  }

  async function handleScreen() {
    if (!selectedJobId) return;
    setScreeningLoading(true);
    try {
      const res = await candidatesApi.screen(Number(id), Number(selectedJobId));
      setScreening(res.data);
    } finally { setScreeningLoading(false); }
  }

  async function handleEmail(type: string, label: string) {
    setEmailLoading(type);
    setActionMsg(null);
    try {
      await gmailApi.sendEmail({ candidate_id: Number(id), email_type: type, job_title: jobs.find(j => j.id === Number(selectedJobId))?.title || "Position" });
      setActionMsg(`✓ ${label} sent to ${candidate?.email}`);
      if (type === "shortlist") updateStatus("shortlisted");
      if (type === "rejection") updateStatus("rejected");
    } catch {
      setActionMsg(`Failed to send ${label}`);
    } finally { setEmailLoading(null); }
  }

  async function handleForwardToRecruiter() {
    if (!forwardRecruiterId) return;
    setEmailLoading("forward");
    setActionMsg(null);
    try {
      const res = await hrPipelineApi.forwardToRecruiter({
        candidate_id: Number(id),
        recruiter_id: Number(forwardRecruiterId),
        notes: forwardNotes || undefined,
      });
      setActionMsg(`✓ Forwarded to ${res.data.assigned_to}`);
      setShowForwardModal(false);
      setForwardNotes("");
      await fetchCandidate();
    } catch {
      setActionMsg("Failed to forward to recruiter");
    } finally { setEmailLoading(null); }
  }

  async function handleRegenerateSummary() {
    setSummaryLoading(true);
    try {
      const res = await agentsApi.regenerateSummary(Number(id));
      if (candidate) setCandidate({ ...candidate, ai_summary: res.data.summary || candidate.ai_summary });
    } finally { setSummaryLoading(false); }
  }

  async function fetchIntelligence() {
    setIntelLoading(true);
    try {
      const res = await agentsApi.getIntelligence(Number(id));
      setIntel(res.data);
    } finally { setIntelLoading(false); }
  }

  async function updateStatus(status: string) {
    await candidatesApi.updateStatus(Number(id), status);
    if (candidate) setCandidate({ ...candidate, status: status as Candidate["status"] });
  }

  if (loading) {
    return (
      <div>
        <Header title="Candidate Profile" />
        <div className="p-6 space-y-4">
          {Array.from({ length: 3 }).map((_, i) => (
            <div key={i} className="h-32 bg-white rounded-xl border border-gray-200 animate-pulse" />
          ))}
        </div>
      </div>
    );
  }

  if (!candidate) return (
    <div className="p-6 text-center text-gray-400">Candidate not found</div>
  );

  const name = candidate.name || `${candidate.first_name} ${candidate.last_name}`;

  return (
    <div>
      <Header
        title={name}
        subtitle={candidate.ai_summary ? undefined : "Candidate Profile"}
      />
      <div className="p-6 space-y-6">
        <button onClick={() => router.back()} className="flex items-center gap-1.5 text-sm text-gray-500 hover:text-gray-700">
          <ChevronLeft className="w-4 h-4" /> Back to candidates
        </button>

        {/* Profile Header */}
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-start gap-6">
              <div className="w-16 h-16 rounded-full bg-brand-600 flex items-center justify-center text-white text-2xl font-bold flex-shrink-0">
                {name[0]}
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <div className="flex items-center gap-3 flex-wrap">
                      <h2 className="text-xl font-bold text-gray-900">{name}</h2>
                      {candidate.is_reapplicant && (
                        <Badge className="bg-purple-100 text-purple-700 flex items-center gap-1">
                          <RefreshCw className="w-3 h-3" /> Reapplicant #{candidate.reapplication_count}
                        </Badge>
                      )}
                    </div>
                    <div className="flex flex-wrap gap-4 mt-2 text-sm text-gray-500">
                      {candidate.email && <span className="flex items-center gap-1"><Mail className="w-3.5 h-3.5" />{candidate.email}</span>}
                      {candidate.phone && <span className="flex items-center gap-1"><Phone className="w-3.5 h-3.5" />{candidate.phone}</span>}
                      {candidate.location && <span className="flex items-center gap-1"><MapPin className="w-3.5 h-3.5" />{candidate.location}</span>}
                    </div>
                    <div className="flex flex-wrap gap-2 mt-3">
                      <Badge className={getDepartmentColor(candidate.department || "Unknown")}>{candidate.department || "Unknown"}</Badge>
                      {candidate.match_score != null && (
                        <Badge className={getMatchScoreBg(candidate.match_score)}>{candidate.match_score.toFixed(0)}% Match</Badge>
                      )}
                      <Badge className={getStatusColor(candidate.status)}>{candidate.status.replace(/_/g, " ")}</Badge>
                    </div>
                  </div>

                  <div className="flex flex-col gap-2 flex-shrink-0">
                    <Select
                      options={STATUS_OPTIONS}
                      value={candidate.status}
                      onChange={(e) => updateStatus(e.target.value)}
                      className="text-xs"
                    />
                    <Button size="sm" variant="outline" onClick={handleRegenerateSummary} loading={summaryLoading}>
                      <Bot className="w-3.5 h-3.5" /> Regen Summary
                    </Button>
                  </div>
                </div>

                {candidate.ai_summary && (
                  <div className="mt-4 p-4 bg-brand-50 rounded-lg border border-brand-100">
                    <p className="text-xs font-semibold text-brand-700 mb-1 flex items-center gap-1.5"><Bot className="w-3.5 h-3.5" /> AI Summary</p>
                    <p className="text-sm text-gray-700">{candidate.ai_summary}</p>
                  </div>
                )}
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Tab Navigation */}
        <div className="flex gap-1 bg-gray-100 rounded-lg p-1 w-fit">
          {(["overview", "experience", "history", "intelligence"] as const).map((tab) => (
            <button
              key={tab}
              onClick={() => { setActiveTab(tab); if (tab === "intelligence" && !intel) fetchIntelligence(); }}
              className={`px-4 py-2 text-sm font-medium rounded-md transition-colors capitalize ${
                activeTab === tab ? "bg-white text-gray-900 shadow-sm" : "text-gray-500 hover:text-gray-700"
              }`}
            >
              {tab}
            </button>
          ))}
        </div>

        {activeTab === "overview" && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 space-y-6">
              {/* Skills */}
              <Card>
                <CardHeader><CardTitle>Skills</CardTitle></CardHeader>
                <CardContent>
                  <div className="flex flex-wrap gap-2">
                    {(candidate.skills || []).map((skill) => (
                      <Badge key={skill} className="bg-gray-100 text-gray-700">{skill}</Badge>
                    ))}
                  </div>
                </CardContent>
              </Card>

              {/* AI Screening */}
              <Card>
                <CardHeader><CardTitle>AI Screening</CardTitle></CardHeader>
                <CardContent className="space-y-3">
                  <div className="flex gap-2">
                    <select
                      value={selectedJobId}
                      onChange={(e) => setSelectedJobId(e.target.value)}
                      className="flex-1 px-3 py-2 border border-gray-300 rounded-lg text-sm"
                    >
                      <option value="">Select a job to screen against...</option>
                      {jobs.map((j) => <option key={j.id} value={j.id}>{j.title}</option>)}
                    </select>
                    <Button size="sm" onClick={handleScreen} loading={screeningLoading} disabled={!selectedJobId}>
                      Screen
                    </Button>
                  </div>

                  {screening && (
                    <div className="space-y-3 pt-2">
                      <div className="flex items-center justify-between">
                        <span className="text-sm font-medium text-gray-700">Match Score</span>
                        <Badge className={getMatchScoreBg(screening.match_score as number)}>
                          {(screening.match_score as number).toFixed(0)}%
                        </Badge>
                      </div>
                      <div className="w-full bg-gray-100 rounded-full h-2">
                        <div className="bg-brand-600 h-2 rounded-full" style={{ width: `${screening.match_score}%` }} />
                      </div>
                      <p className="text-sm font-medium text-gray-700">Recommendation: <span className="text-brand-700">{String(screening.recommendation ?? "")}</span></p>

                      {Array.isArray(screening.strengths) && screening.strengths.length > 0 && (
                        <div>
                          <p className="text-xs font-semibold text-green-700 mb-1 flex items-center gap-1"><Star className="w-3 h-3" /> Strengths</p>
                          <div className="flex flex-wrap gap-1">
                            {(screening.strengths as string[]).map((s) => <Badge key={s} className="bg-green-100 text-green-700 text-xs">{s}</Badge>)}
                          </div>
                        </div>
                      )}

                      {Array.isArray(screening.skill_gaps) && screening.skill_gaps.length > 0 && (
                        <div>
                          <p className="text-xs font-semibold text-red-700 mb-1 flex items-center gap-1"><AlertTriangle className="w-3 h-3" /> Skill Gaps</p>
                          <div className="flex flex-wrap gap-1">
                            {(screening.skill_gaps as string[]).map((s) => <Badge key={s} className="bg-red-100 text-red-700 text-xs">{s}</Badge>)}
                          </div>
                        </div>
                      )}

                      {screening.overall_summary != null ? (
                        <p className="text-sm text-gray-600 italic">{String(screening.overall_summary)}</p>
                      ) : null}
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>

            {/* Right sidebar */}
            <div className="space-y-4">
              {/* Workflow Actions */}
              <Card>
                <CardHeader><CardTitle>Workflow Actions</CardTitle></CardHeader>
                <CardContent className="space-y-2">
                  {actionMsg && (
                    <div className={`text-xs p-2 rounded-lg mb-2 ${actionMsg.startsWith("✓") ? "bg-green-50 text-green-700" : "bg-red-50 text-red-600"}`}>
                      {actionMsg}
                    </div>
                  )}

                  <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider pt-1">HR Actions</p>
                  <Button size="sm" className="w-full bg-indigo-600 hover:bg-indigo-700"
                    onClick={() => setShowForwardModal(true)}>
                    <Send className="w-3.5 h-3.5" /> Forward to Recruiter
                  </Button>

                  <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider pt-2">Recruiter Actions</p>
                  <Button size="sm" className="w-full bg-green-600 hover:bg-green-700"
                    onClick={() => handleEmail("shortlist", "Shortlist email")}
                    loading={emailLoading === "shortlist"}>
                    <UserCheck className="w-3.5 h-3.5" /> Shortlist + Email Candidate
                  </Button>
                  <Button size="sm" variant="outline" className="w-full border-red-200 text-red-600 hover:bg-red-50"
                    onClick={() => handleEmail("rejection", "Rejection email")}
                    loading={emailLoading === "rejection"}>
                    <UserX className="w-3.5 h-3.5" /> Reject + Email Candidate
                  </Button>

                  <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider pt-2">Interview</p>
                  <Button size="sm" variant="outline" className="w-full"
                    onClick={() => handleEmail("interview_invitation", "Interview invitation")}
                    loading={emailLoading === "interview_invitation"}>
                    <Calendar className="w-3.5 h-3.5" /> Send Interview Invite
                  </Button>

                  <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider pt-2">Final Stage</p>
                  <Button size="sm" className="w-full bg-yellow-500 hover:bg-yellow-600 text-white"
                    onClick={() => handleEmail("offer", "Offer email")}
                    loading={emailLoading === "offer"}>
                    <CheckCircle className="w-3.5 h-3.5" /> Send Offer Email
                  </Button>
                </CardContent>
              </Card>

              {/* Stats */}
              <Card>
                <CardHeader><CardTitle>Profile Stats</CardTitle></CardHeader>
                <CardContent className="space-y-3">
                  <div className="flex items-center justify-between text-sm">
                    <span className="flex items-center gap-1.5 text-gray-500"><Clock className="w-3.5 h-3.5" /> Experience</span>
                    <span className="font-medium">{candidate.experience_years}y</span>
                  </div>
                  <div className="flex items-center justify-between text-sm">
                    <span className="flex items-center gap-1.5 text-gray-500"><Code className="w-3.5 h-3.5" /> Skills</span>
                    <span className="font-medium">{candidate.skills?.length || 0}</span>
                  </div>
                  <div className="flex items-center justify-between text-sm">
                    <span className="flex items-center gap-1.5 text-gray-500"><Award className="w-3.5 h-3.5" /> Certifications</span>
                    <span className="font-medium">{candidate.certifications?.length || 0}</span>
                  </div>
                  <div className="flex items-center justify-between text-sm">
                    <span className="flex items-center gap-1.5 text-gray-500"><GraduationCap className="w-3.5 h-3.5" /> Education</span>
                    <span className="font-medium">{candidate.education?.length || 0}</span>
                  </div>
                </CardContent>
              </Card>
            </div>
          </div>
        )}

        {activeTab === "experience" && (
          <div className="space-y-6">
            {/* Work Experience */}
            {(candidate.work_experience || []).length > 0 && (
              <Card>
                <CardHeader><CardTitle className="flex items-center gap-2"><Briefcase className="w-4 h-4" /> Work Experience</CardTitle></CardHeader>
                <CardContent className="space-y-6">
                  {candidate.work_experience.map((w, i) => (
                    <div key={i} className="relative pl-4 border-l-2 border-brand-200">
                      <p className="font-semibold text-gray-900">{w.title}</p>
                      <p className="text-sm text-brand-600">{w.company}</p>
                      <p className="text-xs text-gray-500">{w.start_date} — {w.end_date || "Present"}</p>
                      {w.responsibilities?.length > 0 && (
                        <ul className="mt-2 space-y-1">
                          {w.responsibilities.slice(0, 4).map((r, j) => (
                            <li key={j} className="text-sm text-gray-600 flex gap-2"><span className="text-brand-500 mt-1">•</span>{r}</li>
                          ))}
                        </ul>
                      )}
                    </div>
                  ))}
                </CardContent>
              </Card>
            )}

            {/* Education */}
            {(candidate.education || []).length > 0 && (
              <Card>
                <CardHeader><CardTitle className="flex items-center gap-2"><GraduationCap className="w-4 h-4" /> Education</CardTitle></CardHeader>
                <CardContent className="space-y-4">
                  {candidate.education.map((e, i) => (
                    <div key={i}>
                      <p className="font-semibold text-gray-900">{e.degree} in {e.field}</p>
                      <p className="text-sm text-gray-500">{e.institution} {e.year ? `• ${e.year}` : ""}</p>
                    </div>
                  ))}
                </CardContent>
              </Card>
            )}

            {/* Projects */}
            {(candidate.projects || []).length > 0 && (
              <Card>
                <CardHeader><CardTitle className="flex items-center gap-2"><Code className="w-4 h-4" /> Projects</CardTitle></CardHeader>
                <CardContent className="space-y-4">
                  {candidate.projects.map((p, i) => (
                    <div key={i}>
                      <p className="font-semibold text-gray-900">{p.name}</p>
                      <p className="text-sm text-gray-600 mt-0.5">{p.description}</p>
                      <div className="flex flex-wrap gap-1 mt-2">
                        {p.technologies.map((t) => <Badge key={t} className="bg-gray-100 text-gray-700 text-xs">{t}</Badge>)}
                      </div>
                    </div>
                  ))}
                </CardContent>
              </Card>
            )}
          </div>
        )}

        {activeTab === "history" && (
          <Card>
            <CardHeader><CardTitle>Application History</CardTitle></CardHeader>
            <CardContent>
              {candidate.communication_history && candidate.communication_history.length > 0 ? (
                <div className="space-y-3">
                  {candidate.communication_history.map((comm, i) => (
                    <div key={i} className="flex items-start gap-3 p-3 bg-gray-50 rounded-lg">
                      <div className="w-8 h-8 rounded-full bg-brand-100 flex items-center justify-center flex-shrink-0">
                        <Send className="w-3.5 h-3.5 text-brand-600" />
                      </div>
                      <div>
                        <p className="text-sm font-medium text-gray-900 capitalize">{comm.type.replace(/_/g, " ")}</p>
                        <p className="text-xs text-gray-500">{comm.job_title} • {formatDate(comm.sent_at)}</p>
                      </div>
                      <Badge className={`ml-auto text-xs ${comm.status === "mock_sent" ? "bg-gray-100 text-gray-600" : "bg-green-100 text-green-700"}`}>
                        {comm.status || "sent"}
                      </Badge>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-gray-400 text-center py-6">No communication history yet</p>
              )}
            </CardContent>
          </Card>
        )}

        {activeTab === "intelligence" && (
          <div className="space-y-6">
            {intelLoading ? (
              <div className="h-40 bg-white rounded-xl border border-gray-200 animate-pulse" />
            ) : intel && !(intel as { is_reapplicant?: boolean }).is_reapplicant === false ? (
              <div className="space-y-4">
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <Bot className="w-4 h-4" /> Candidate Intelligence Report
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="grid grid-cols-2 gap-4">
                      <div className="p-3 bg-gray-50 rounded-lg">
                        <p className="text-xs text-gray-500">Total Applications</p>
                        <p className="text-lg font-bold text-gray-900">{(intel as { application_count?: number }).application_count}</p>
                      </div>
                      <div className="p-3 bg-gray-50 rounded-lg">
                        <p className="text-xs text-gray-500">Growth Assessment</p>
                        <p className="text-sm font-semibold text-gray-900">{(intel as { growth_assessment?: string }).growth_assessment}</p>
                      </div>
                    </div>

                    {(intel as { ai_growth_analysis?: string }).ai_growth_analysis && (
                      <div className="p-4 bg-brand-50 rounded-lg">
                        <p className="text-xs font-semibold text-brand-700 mb-2">AI Growth Analysis</p>
                        <p className="text-sm text-gray-700">{(intel as { ai_growth_analysis: string }).ai_growth_analysis}</p>
                      </div>
                    )}

                    <div className="grid grid-cols-2 gap-4">
                      {(intel as { new_skills_since_last_application?: string[] }).new_skills_since_last_application?.length ? (
                        <div>
                          <p className="text-xs font-semibold text-green-700 mb-2">New Skills</p>
                          <div className="flex flex-wrap gap-1">
                            {(intel as { new_skills_since_last_application: string[] }).new_skills_since_last_application.map((s) => (
                              <Badge key={s} className="bg-green-100 text-green-700 text-xs">{s}</Badge>
                            ))}
                          </div>
                        </div>
                      ) : null}
                      {(intel as { new_certifications?: string[] }).new_certifications?.length ? (
                        <div>
                          <p className="text-xs font-semibold text-blue-700 mb-2">New Certifications</p>
                          <div className="flex flex-wrap gap-1">
                            {(intel as { new_certifications: string[] }).new_certifications.map((c) => (
                              <Badge key={c} className="bg-blue-100 text-blue-700 text-xs">{c}</Badge>
                            ))}
                          </div>
                        </div>
                      ) : null}
                    </div>

                    <div className="p-3 bg-yellow-50 border border-yellow-200 rounded-lg">
                      <p className="text-xs font-semibold text-yellow-700 mb-1">Updated Recommendation</p>
                      <p className="text-sm font-bold text-yellow-800">{(intel as { updated_recommendation?: string }).updated_recommendation}</p>
                    </div>

                    {(intel as { recruiter_note?: string }).recruiter_note && (
                      <div className="p-3 bg-gray-50 rounded-lg">
                        <p className="text-xs font-semibold text-gray-600 mb-1">Recruiter Note</p>
                        <p className="text-sm text-gray-700">{(intel as { recruiter_note: string }).recruiter_note}</p>
                      </div>
                    )}
                  </CardContent>
                </Card>
              </div>
            ) : (
              <Card>
                <CardContent className="py-8 text-center text-sm text-gray-400">
                  {candidate.is_reapplicant ? "Loading intelligence..." : "This is a first-time applicant — no prior application history"}
                </CardContent>
              </Card>
            )}
          </div>
        )}
      </div>

      {/* Forward to Recruiter Modal */}
      {showForwardModal && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl w-full max-w-md shadow-2xl">
            <div className="p-6 border-b border-gray-100">
              <h2 className="text-lg font-bold text-gray-900">Forward to Recruiter</h2>
              <p className="text-sm text-gray-500">{name}</p>
            </div>
            <div className="p-6 space-y-4">
              <div>
                <label className="block text-xs font-medium text-gray-700 mb-1">Assign Recruiter</label>
                <select
                  value={forwardRecruiterId}
                  onChange={e => setForwardRecruiterId(Number(e.target.value))}
                  className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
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
                  value={forwardNotes}
                  onChange={e => setForwardNotes(e.target.value)}
                  className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 resize-none"
                />
              </div>
              {actionMsg && (
                <p className={`text-xs font-medium ${actionMsg.startsWith("✓") ? "text-green-600" : "text-red-600"}`}>
                  {actionMsg}
                </p>
              )}
            </div>
            <div className="p-6 pt-0 flex gap-3">
              <Button variant="outline" onClick={() => setShowForwardModal(false)} className="flex-1">
                Cancel
              </Button>
              <Button
                onClick={handleForwardToRecruiter}
                loading={emailLoading === "forward"}
                disabled={!forwardRecruiterId}
                className="flex-1 bg-indigo-600 hover:bg-indigo-700"
              >
                <Send className="w-3.5 h-3.5 mr-1.5" /> Forward
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
