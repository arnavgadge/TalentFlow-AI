"use client";

import { useEffect, useState, useCallback } from "react";
import { dashboardApi, gmailApi } from "@/lib/api";
import { Header } from "@/components/layout/Header";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { formatDateTime } from "@/lib/utils";
import type { DashboardStats, Interview } from "@/types";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell,
} from "recharts";
import {
  Users, Briefcase, Calendar, TrendingUp, RefreshCw, Star,
  Mail, CheckCircle, XCircle, Inbox, Loader2, UserPlus,
} from "lucide-react";

const COLORS = ["#6366f1", "#8b5cf6", "#a78bfa", "#06b6d4", "#f59e0b", "#10b981", "#f43f5e", "#64748b"];
const FUNNEL_COLORS: Record<string, string> = {
  applied: "#6366f1", screening: "#8b5cf6", shortlisted: "#06b6d4",
  interview_scheduled: "#0891b2", interviewed: "#10b981",
  offer_sent: "#f59e0b", hired: "#22c55e", rejected: "#ef4444",
};

interface GmailStatus {
  connected: boolean;
  sender_email?: string;
  messages_total?: number;
  message?: string;
}

interface InboxResult {
  processed: number;
  skipped: number;
  new_candidates: { name: string; email: string; candidate_id: number }[];
  skip_breakdown?: Record<string, number>;
  acceptance_threshold?: number;
  message?: string;
  error?: string;
}

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [interviews, setInterviews] = useState<Interview[]>([]);
  const [loading, setLoading] = useState(true);
  const [gmailStatus, setGmailStatus] = useState<GmailStatus | null>(null);
  const [polling, setPolling] = useState(false);
  const [inboxResult, setInboxResult] = useState<InboxResult | null>(null);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [s, i, g] = await Promise.all([
        dashboardApi.stats(),
        dashboardApi.upcomingInterviews(),
        gmailApi.status(),
      ]);
      setStats(s.data);
      setInterviews(i.data.interviews || []);
      setGmailStatus(g.data);
    } finally { setLoading(false); }
  }, []);

  useEffect(() => { fetchData(); }, [fetchData]);

  async function pollInbox() {
    setPolling(true);
    setInboxResult(null);
    try {
      const res = await gmailApi.pollInbox();
      setInboxResult(res.data);
      if ((res.data.processed || 0) > 0) fetchData();
    } finally { setPolling(false); }
  }

  const departmentData = stats
    ? Object.entries(stats.by_department).map(([name, value]) => ({ name, value }))
    : [];

  const funnelData = stats
    ? Object.entries(stats.hiring_funnel)
        .filter(([, v]) => v > 0)
        .map(([name, value]) => ({
          name: name.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()),
          value, fill: FUNNEL_COLORS[name] || "#6366f1",
        }))
    : [];

  const cards = [
    { label: "Total Candidates", value: stats?.total_candidates ?? "—", icon: Users, color: "bg-brand-50 text-brand-600" },
    { label: "Active Jobs", value: stats?.total_active_jobs ?? "—", icon: Briefcase, color: "bg-green-50 text-green-600" },
    { label: "Upcoming Interviews", value: stats?.upcoming_interviews ?? "—", icon: Calendar, color: "bg-cyan-50 text-cyan-600" },
    { label: "Avg Match Score", value: stats ? `${stats.average_match_score}%` : "—", icon: TrendingUp, color: "bg-yellow-50 text-yellow-600" },
    { label: "Reapplicants", value: stats?.reapplicants ?? "—", icon: RefreshCw, color: "bg-purple-50 text-purple-600" },
    { label: "Shortlisted", value: stats?.by_status?.shortlisted ?? "—", icon: Star, color: "bg-orange-50 text-orange-600" },
  ];

  if (loading) {
    return (
      <div>
        <Header title="Dashboard" subtitle="Recruitment pipeline overview" />
        <div className="p-6 grid grid-cols-3 gap-4">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="h-28 bg-white rounded-xl border border-gray-200 animate-pulse" />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div>
      <Header title="Dashboard" subtitle="Recruitment pipeline overview" />
      <div className="p-6 space-y-6">

        {/* Gmail Integration Panel */}
        <Card className={`border-2 ${gmailStatus?.connected ? "border-green-200 bg-green-50/30" : "border-orange-200 bg-orange-50/30"}`}>
          <CardContent className="py-4">
            <div className="flex items-center justify-between flex-wrap gap-4">
              <div className="flex items-center gap-3">
                <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${gmailStatus?.connected ? "bg-green-100" : "bg-orange-100"}`}>
                  <Mail className={`w-5 h-5 ${gmailStatus?.connected ? "text-green-600" : "text-orange-500"}`} />
                </div>
                <div>
                  <div className="flex items-center gap-2">
                    <p className="font-semibold text-gray-900 text-sm">Gmail Integration</p>
                    {gmailStatus?.connected
                      ? <CheckCircle className="w-4 h-4 text-green-500" />
                      : <XCircle className="w-4 h-4 text-orange-400" />
                    }
                  </div>
                  <p className="text-xs text-gray-500">
                    {gmailStatus?.connected
                      ? `Connected · ${gmailStatus.sender_email}`
                      : gmailStatus?.message || "Not connected — run gmail_auth.py"
                    }
                  </p>
                </div>
              </div>

              {gmailStatus?.connected && (
                <div className="flex items-center gap-3">
                  {inboxResult && (
                    <div className="text-right">
                      {inboxResult.error ? (
                        <p className="text-xs text-red-600">{inboxResult.error}</p>
                      ) : inboxResult.processed > 0 ? (
                        <div>
                          <p className="text-xs font-semibold text-green-700">
                            {inboxResult.processed} new candidate{inboxResult.processed > 1 ? "s" : ""} found!
                          </p>
                          {inboxResult.new_candidates?.map((c) => (
                            <p key={c.candidate_id} className="text-xs text-gray-600">
                              <UserPlus className="w-3 h-3 inline mr-1" />{c.name}
                            </p>
                          ))}
                        </div>
                      ) : (
                        <div className="text-right">
                          <p className="text-xs text-gray-500">{inboxResult.message || "No new resumes found"}</p>
                          {inboxResult.skip_breakdown && Object.keys(inboxResult.skip_breakdown).length > 0 && (
                            <div className="mt-1 flex flex-wrap gap-1 justify-end">
                              {Object.entries(inboxResult.skip_breakdown).map(([reason, count]) => (
                                <span key={reason} className="text-xs bg-gray-100 text-gray-600 px-1.5 py-0.5 rounded font-mono">
                                  {reason}: {count}
                                </span>
                              ))}
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  )}
                  <Button onClick={pollInbox} loading={polling} size="sm">
                    {polling ? <Loader2 className="w-4 h-4 animate-spin" /> : <Inbox className="w-4 h-4" />}
                    Check Inbox
                  </Button>
                </div>
              )}
            </div>
          </CardContent>
        </Card>

        {/* Stat Cards */}
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
          {cards.map((c) => {
            const Icon = c.icon;
            return (
              <Card key={c.label} className="p-4">
                <div className={`w-9 h-9 rounded-lg ${c.color} flex items-center justify-center mb-3`}>
                  <Icon className="w-4 h-4" />
                </div>
                <p className="text-2xl font-bold text-gray-900">{c.value}</p>
                <p className="text-xs text-gray-500 mt-0.5">{c.label}</p>
              </Card>
            );
          })}
        </div>

        {/* Charts */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card>
            <CardHeader><CardTitle>Hiring Funnel</CardTitle></CardHeader>
            <CardContent>
              {funnelData.length === 0 ? (
                <div className="h-60 flex items-center justify-center text-sm text-gray-400">No pipeline data yet</div>
              ) : (
                <ResponsiveContainer width="100%" height={240}>
                  <BarChart data={funnelData} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                    <XAxis type="number" tick={{ fontSize: 11 }} />
                    <YAxis dataKey="name" type="category" tick={{ fontSize: 11 }} width={120} />
                    <Tooltip />
                    <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                      {funnelData.map((e, i) => <Cell key={i} fill={e.fill} />)}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader><CardTitle>Candidates by Department</CardTitle></CardHeader>
            <CardContent>
              {departmentData.length === 0 ? (
                <div className="h-60 flex items-center justify-center text-sm text-gray-400">No data yet</div>
              ) : (
                <div className="flex items-center gap-4">
                  <ResponsiveContainer width="55%" height={200}>
                    <PieChart>
                      <Pie data={departmentData} cx="50%" cy="50%" innerRadius={50} outerRadius={80} dataKey="value" paddingAngle={2}>
                        {departmentData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                      </Pie>
                      <Tooltip />
                    </PieChart>
                  </ResponsiveContainer>
                  <div className="flex-1 space-y-1.5">
                    {departmentData.map((item, i) => (
                      <div key={item.name} className="flex items-center gap-2">
                        <div className="w-2.5 h-2.5 rounded-full flex-shrink-0" style={{ backgroundColor: COLORS[i % COLORS.length] }} />
                        <span className="text-xs text-gray-600 truncate">{item.name}</span>
                        <span className="text-xs font-semibold text-gray-900 ml-auto">{item.value}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Upcoming Interviews */}
        <Card>
          <CardHeader><CardTitle>Upcoming Interviews</CardTitle></CardHeader>
          <CardContent className="p-0">
            {interviews.length === 0 ? (
              <div className="px-6 py-8 text-center text-sm text-gray-400">No upcoming interviews scheduled</div>
            ) : (
              <div className="divide-y divide-gray-100">
                {interviews.map((iv) => (
                  <div key={iv.id} className="px-6 py-4 flex items-center gap-4">
                    <div className="w-8 h-8 rounded-full bg-brand-100 flex items-center justify-center text-brand-700 font-semibold text-sm flex-shrink-0">
                      {iv.candidate_name?.[0] || "?"}
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-gray-900">{iv.candidate_name}</p>
                      <p className="text-xs text-gray-500">{iv.job_title}</p>
                    </div>
                    <Badge className="bg-brand-100 text-brand-800">{iv.interview_type}</Badge>
                    <div className="text-right">
                      <p className="text-xs font-medium text-gray-900">{formatDateTime(iv.scheduled_at)}</p>
                      {iv.meeting_link && (
                        <a href={iv.meeting_link} target="_blank" rel="noopener noreferrer" className="text-xs text-brand-600 hover:underline">Join</a>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
