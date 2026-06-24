"use client";

import { useEffect, useState } from "react";
import { jobsApi } from "@/lib/api";
import { Header } from "@/components/layout/Header";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Select } from "@/components/ui/Select";
import { getStatusColor } from "@/lib/utils";
import type { Job } from "@/types";
import { Plus, Briefcase, MapPin, Users, ChevronRight, X } from "lucide-react";

export default function JobsPage() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [creating, setCreating] = useState(false);
  const [form, setForm] = useState({
    title: "", department: "", description: "", requirements: "",
    required_skills_str: "", min_experience_years: "0", location: "", remote_allowed: false,
  });

  useEffect(() => { fetchJobs(); }, []);

  async function fetchJobs() {
    setLoading(true);
    try {
      const res = await jobsApi.list({ status: "open" });
      setJobs(res.data.jobs);
      setTotal(res.data.total);
    } finally { setLoading(false); }
  }

  async function createJob() {
    setCreating(true);
    try {
      await jobsApi.create({
        ...form,
        required_skills: form.required_skills_str.split(",").map((s) => s.trim()).filter(Boolean),
        min_experience_years: parseFloat(form.min_experience_years) || 0,
      });
      setShowCreate(false);
      fetchJobs();
    } finally { setCreating(false); }
  }

  return (
    <div>
      <Header title="Jobs" subtitle={`${total} open positions`} />
      <div className="p-6 space-y-4">
        <div className="flex justify-end">
          <Button onClick={() => setShowCreate(true)}><Plus className="w-4 h-4" /> Post Job</Button>
        </div>

        {loading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {Array.from({ length: 6 }).map((_, i) => (
              <div key={i} className="h-48 bg-white rounded-xl border border-gray-200 animate-pulse" />
            ))}
          </div>
        ) : jobs.length === 0 ? (
          <div className="text-center py-16 text-gray-400">
            <Briefcase className="w-12 h-12 mx-auto mb-3 opacity-50" />
            <p>No open jobs. Post a new position to get started.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {jobs.map((job) => (
              <Card key={job.id} className="hover:shadow-md transition-shadow cursor-pointer">
                <CardContent className="pt-5 pb-5">
                  <div className="flex items-start justify-between gap-2 mb-3">
                    <div>
                      <h3 className="font-semibold text-gray-900">{job.title}</h3>
                      <p className="text-xs text-gray-500 mt-0.5">{job.department}</p>
                    </div>
                    <Badge className={getStatusColor(job.status)}>{job.status}</Badge>
                  </div>

                  <div className="flex flex-wrap gap-2 mb-3 text-xs text-gray-500">
                    {job.location && (
                      <span className="flex items-center gap-1"><MapPin className="w-3 h-3" />{job.location}</span>
                    )}
                    {job.remote_allowed && <Badge className="bg-green-100 text-green-700">Remote OK</Badge>}
                    <span className="flex items-center gap-1"><Users className="w-3 h-3" />{job.min_experience_years}+ yrs</span>
                  </div>

                  <div className="flex flex-wrap gap-1 mb-3">
                    {(job.required_skills || []).slice(0, 4).map((s) => (
                      <Badge key={s} className="bg-gray-100 text-gray-700 text-xs">{s}</Badge>
                    ))}
                    {(job.required_skills || []).length > 4 && (
                      <Badge className="bg-gray-100 text-gray-500 text-xs">+{job.required_skills.length - 4}</Badge>
                    )}
                  </div>

                  <p className="text-xs text-gray-500 line-clamp-2">{job.description}</p>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>

      {/* Create Job Modal */}
      {showCreate && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl shadow-xl w-full max-w-2xl max-h-[90vh] overflow-y-auto">
            <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between sticky top-0 bg-white">
              <h2 className="text-lg font-semibold">Post New Job</h2>
              <button onClick={() => setShowCreate(false)}><X className="w-5 h-5 text-gray-400 hover:text-gray-600" /></button>
            </div>
            <div className="p-6 space-y-4">
              <Input label="Job Title" placeholder="Senior Backend Engineer" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
              <Select label="Department" value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })} options={[
                { value: "Backend Engineering", label: "Backend Engineering" },
                { value: "Frontend Engineering", label: "Frontend Engineering" },
                { value: "AI/ML", label: "AI/ML" },
                { value: "Data Science", label: "Data Science" },
                { value: "DevOps", label: "DevOps" },
                { value: "Product", label: "Product" },
                { value: "QA", label: "QA" },
              ]} placeholder="Select department" />
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Job Description</label>
                <textarea
                  rows={4}
                  placeholder="Describe the role..."
                  value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Requirements</label>
                <textarea
                  rows={3}
                  placeholder="List requirements..."
                  value={form.requirements}
                  onChange={(e) => setForm({ ...form, requirements: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
                />
              </div>
              <Input label="Required Skills (comma-separated)" placeholder="Python, FastAPI, PostgreSQL, Docker" value={form.required_skills_str} onChange={(e) => setForm({ ...form, required_skills_str: e.target.value })} />
              <div className="grid grid-cols-2 gap-3">
                <Input label="Min. Experience (years)" type="number" value={form.min_experience_years} onChange={(e) => setForm({ ...form, min_experience_years: e.target.value })} />
                <Input label="Location" placeholder="San Francisco, CA" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} />
              </div>
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" checked={form.remote_allowed} onChange={(e) => setForm({ ...form, remote_allowed: e.target.checked })} className="rounded" />
                Remote work allowed
              </label>
              <div className="flex gap-3 pt-2">
                <Button variant="outline" className="flex-1" onClick={() => setShowCreate(false)}>Cancel</Button>
                <Button className="flex-1" loading={creating} onClick={createJob} disabled={!form.title || !form.department || !form.description}>Post Job</Button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
