"use client";

import { useEffect, useState } from "react";
import { interviewsApi, candidatesApi, jobsApi } from "@/lib/api";
import { Header } from "@/components/layout/Header";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { getStatusColor, formatDateTime } from "@/lib/utils";
import type { Interview } from "@/types";
import { Calendar, Video, Clock, User, ChevronRight, Plus, X, FileText } from "lucide-react";

export default function InterviewsPage() {
  const [interviews, setInterviews] = useState<Interview[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [showSchedule, setShowSchedule] = useState(false);
  const [scheduling, setScheduling] = useState(false);
  const [selectedInterview, setSelectedInterview] = useState<Interview | null>(null);
  const [brief, setBrief] = useState<Record<string, unknown> | null>(null);
  const [briefLoading, setBriefLoading] = useState(false);
  const [scheduleForm, setScheduleForm] = useState({
    candidate_id: "", job_id: "", interview_type: "Technical", duration_minutes: "60", auto_assign: true,
  });

  useEffect(() => { fetchInterviews(); }, []);

  async function fetchInterviews() {
    setLoading(true);
    try {
      const res = await interviewsApi.list();
      setInterviews(res.data.interviews);
      setTotal(res.data.total);
    } finally { setLoading(false); }
  }

  async function scheduleInterview() {
    setScheduling(true);
    try {
      await interviewsApi.schedule({
        candidate_id: Number(scheduleForm.candidate_id),
        job_id: Number(scheduleForm.job_id),
        interview_type: scheduleForm.interview_type,
        duration_minutes: Number(scheduleForm.duration_minutes),
        auto_assign_interviewer: scheduleForm.auto_assign,
      });
      setShowSchedule(false);
      fetchInterviews();
    } finally { setScheduling(false); }
  }

  async function fetchBrief(interviewId: number) {
    setBriefLoading(true);
    try {
      const res = await interviewsApi.getBrief(interviewId);
      setBrief(res.data);
    } finally { setBriefLoading(false); }
  }

  return (
    <div>
      <Header title="Interviews" subtitle={`${total} interviews`} />
      <div className="p-6 space-y-4">
        <div className="flex justify-end">
          <Button onClick={() => setShowSchedule(true)}><Plus className="w-4 h-4" /> Schedule Interview</Button>
        </div>

        {loading ? (
          <div className="space-y-3">
            {Array.from({ length: 5 }).map((_, i) => (
              <div key={i} className="h-20 bg-white rounded-xl border border-gray-200 animate-pulse" />
            ))}
          </div>
        ) : interviews.length === 0 ? (
          <div className="text-center py-16 text-gray-400">
            <Calendar className="w-12 h-12 mx-auto mb-3 opacity-50" />
            <p>No interviews scheduled yet</p>
          </div>
        ) : (
          <Card>
            <div className="divide-y divide-gray-100">
              {interviews.map((iv) => (
                <div key={iv.id} className="p-4 flex items-center gap-4 hover:bg-gray-50">
                  <div className="w-10 h-10 rounded-xl bg-brand-50 flex items-center justify-center flex-shrink-0">
                    <Calendar className="w-5 h-5 text-brand-600" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <p className="text-sm font-semibold text-gray-900">{iv.candidate_name || `Candidate #${iv.candidate_id}`}</p>
                      <Badge className={getStatusColor(iv.status)}>{iv.status}</Badge>
                    </div>
                    <div className="flex gap-4 text-xs text-gray-500 mt-0.5">
                      <span className="flex items-center gap-1"><Clock className="w-3 h-3" />{formatDateTime(iv.scheduled_at)}</span>
                      <span className="flex items-center gap-1"><User className="w-3 h-3" />{iv.interview_type}</span>
                      <span>{iv.duration_minutes}min</span>
                    </div>
                  </div>
                  <div className="flex items-center gap-2 flex-shrink-0">
                    {iv.meeting_link && (
                      <a href={iv.meeting_link} target="_blank" rel="noopener noreferrer">
                        <Button size="sm" variant="outline"><Video className="w-3.5 h-3.5" /> Join</Button>
                      </a>
                    )}
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => { setSelectedInterview(iv); fetchBrief(iv.id); }}
                    >
                      <FileText className="w-3.5 h-3.5" /> Brief
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          </Card>
        )}
      </div>

      {/* Schedule Modal */}
      {showSchedule && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl shadow-xl w-full max-w-md">
            <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between">
              <h2 className="text-lg font-semibold">Schedule Interview</h2>
              <button onClick={() => setShowSchedule(false)}><X className="w-5 h-5 text-gray-400 hover:text-gray-600" /></button>
            </div>
            <div className="p-6 space-y-4">
              <Input label="Candidate ID" type="number" placeholder="Enter candidate ID" value={scheduleForm.candidate_id} onChange={(e) => setScheduleForm({ ...scheduleForm, candidate_id: e.target.value })} />
              <Input label="Job ID" type="number" placeholder="Enter job ID" value={scheduleForm.job_id} onChange={(e) => setScheduleForm({ ...scheduleForm, job_id: e.target.value })} />
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Interview Type</label>
                <select value={scheduleForm.interview_type} onChange={(e) => setScheduleForm({ ...scheduleForm, interview_type: e.target.value })} className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-500">
                  {["Phone Screen", "Technical", "System Design", "Behavioral", "Panel", "Final Round"].map((t) => (
                    <option key={t} value={t}>{t}</option>
                  ))}
                </select>
              </div>
              <Input label="Duration (minutes)" type="number" value={scheduleForm.duration_minutes} onChange={(e) => setScheduleForm({ ...scheduleForm, duration_minutes: e.target.value })} />
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" checked={scheduleForm.auto_assign} onChange={(e) => setScheduleForm({ ...scheduleForm, auto_assign: e.target.checked })} className="rounded" />
                Auto-assign best interviewer
              </label>
              <div className="flex gap-3">
                <Button variant="outline" className="flex-1" onClick={() => setShowSchedule(false)}>Cancel</Button>
                <Button className="flex-1" loading={scheduling} onClick={scheduleInterview} disabled={!scheduleForm.candidate_id || !scheduleForm.job_id}>
                  Schedule
                </Button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Interview Brief Modal */}
      {selectedInterview && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl shadow-xl w-full max-w-2xl max-h-[90vh] overflow-y-auto">
            <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between sticky top-0 bg-white">
              <h2 className="text-lg font-semibold">Interview Preparation Brief</h2>
              <button onClick={() => { setSelectedInterview(null); setBrief(null); }}>
                <X className="w-5 h-5 text-gray-400 hover:text-gray-600" />
              </button>
            </div>
            <div className="p-6">
              {briefLoading ? (
                <div className="space-y-4">
                  {Array.from({ length: 4 }).map((_, i) => <div key={i} className="h-16 bg-gray-100 rounded animate-pulse" />)}
                </div>
              ) : brief ? (
                <div className="space-y-5">
                  <div className="p-4 bg-brand-50 rounded-xl">
                    <p className="text-xs font-semibold text-brand-700 mb-2">Candidate Summary</p>
                    <p className="text-sm text-gray-700">{brief.candidate_summary as string}</p>
                  </div>

                  {(brief.key_strengths as string[])?.length > 0 && (
                    <div>
                      <p className="text-sm font-semibold text-gray-900 mb-2">Key Strengths</p>
                      <ul className="space-y-1">
                        {(brief.key_strengths as string[]).map((s, i) => (
                          <li key={i} className="text-sm text-green-700 flex gap-2"><span>✓</span>{s}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {(brief.areas_of_concern as string[])?.length > 0 && (
                    <div>
                      <p className="text-sm font-semibold text-gray-900 mb-2">Areas to Probe</p>
                      <ul className="space-y-1">
                        {(brief.areas_of_concern as string[]).map((c, i) => (
                          <li key={i} className="text-sm text-red-600 flex gap-2"><span>!</span>{c}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {(brief.suggested_questions as { category: string; question: string; why_ask: string }[])?.length > 0 && (
                    <div>
                      <p className="text-sm font-semibold text-gray-900 mb-3">Suggested Questions</p>
                      <div className="space-y-3">
                        {(brief.suggested_questions as { category: string; question: string; why_ask: string }[]).map((q, i) => (
                          <div key={i} className="p-3 bg-gray-50 rounded-lg">
                            <p className="text-xs font-semibold text-brand-600 mb-1">{q.category}</p>
                            <p className="text-sm text-gray-900 font-medium">{q.question}</p>
                            <p className="text-xs text-gray-500 mt-1 italic">{q.why_ask}</p>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              ) : <p className="text-gray-400 text-center py-8">No brief available</p>}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
