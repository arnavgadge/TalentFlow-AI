"use client";

import { useEffect, useState, useCallback } from "react";
import Link from "next/link";
import { gmailApi } from "@/lib/api";
import { Header } from "@/components/layout/Header";
import { Button } from "@/components/ui/Button";
import {
  Mail, Paperclip, RefreshCw, CheckCircle2, XCircle,
  User, Clock, ChevronRight, Loader2, AlertTriangle,
  Inbox,
} from "lucide-react";

// ── Types ──────────────────────────────────────────────────────────────────────

interface AttachmentMeta {
  filename: string;
  mime_type: string;
  size_bytes: number;
}

interface InboxEmail {
  message_id: string;
  sender_raw: string;
  sender_email: string;
  sender_name: string;
  subject: string;
  date: string;
  body_preview: string;
  body_full: string;
  attachments: AttachmentMeta[];
  has_attachments: boolean;
  already_candidate: boolean;
}

interface AcceptResult {
  success?: boolean;
  error?: string;
  message?: string;
  candidate_id?: number;
  candidate_name?: string;
  email?: string;
  department?: string;
  skills?: string[];
  experience_years?: number;
  resume_source?: string;
}

// ── Helpers ────────────────────────────────────────────────────────────────────

function formatDate(dateStr: string): string {
  if (!dateStr) return "";
  try {
    const d = new Date(dateStr);
    const now = new Date();
    const diffMs = now.getTime() - d.getTime();
    const diffH = diffMs / (1000 * 60 * 60);
    if (diffH < 24) return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    if (diffH < 48) return "Yesterday";
    return d.toLocaleDateString([], { month: "short", day: "numeric" });
  } catch {
    return dateStr.slice(0, 16);
  }
}

function fileSizeLabel(bytes: number): string {
  if (!bytes) return "";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

// ── Email list item ────────────────────────────────────────────────────────────

function EmailListItem({
  email,
  selected,
  dismissed,
  accepted,
  onClick,
}: {
  email: InboxEmail;
  selected: boolean;
  dismissed: boolean;
  accepted: boolean;
  onClick: () => void;
}) {
  if (dismissed || accepted) return null;

  return (
    <button
      onClick={onClick}
      className={`w-full text-left px-4 py-3.5 border-b border-gray-100 transition-colors hover:bg-gray-50 ${
        selected ? "bg-brand-50 border-l-2 border-l-brand-500" : ""
      }`}
    >
      <div className="flex items-start gap-3">
        {/* Avatar */}
        <div className="w-8 h-8 rounded-full bg-gray-200 flex items-center justify-center flex-shrink-0 text-gray-600 font-semibold text-xs">
          {(email.sender_name || email.sender_email)[0]?.toUpperCase() || "?"}
        </div>

        <div className="flex-1 min-w-0">
          {/* Sender + date */}
          <div className="flex items-center justify-between gap-2">
            <p className="text-sm font-semibold text-gray-900 truncate">
              {email.sender_name || email.sender_email}
            </p>
            <span className="text-xs text-gray-400 flex-shrink-0">{formatDate(email.date)}</span>
          </div>

          {/* Subject */}
          <p className="text-xs text-gray-700 truncate mt-0.5">{email.subject}</p>

          {/* Preview + badges */}
          <div className="flex items-center gap-2 mt-1">
            <p className="text-xs text-gray-400 truncate flex-1">{email.body_preview.slice(0, 80)}</p>
            {email.has_attachments && (
              <Paperclip className="w-3 h-3 text-indigo-400 flex-shrink-0" />
            )}
            {email.already_candidate && (
              <span className="text-xs bg-blue-100 text-blue-700 px-1 rounded flex-shrink-0">exists</span>
            )}
          </div>
        </div>
      </div>
    </button>
  );
}

// ── Email preview panel ────────────────────────────────────────────────────────

function EmailPreview({
  email,
  onAccept,
  onDismiss,
  accepting,
  dismissing,
  acceptResult,
}: {
  email: InboxEmail;
  onAccept: () => void;
  onDismiss: () => void;
  accepting: boolean;
  dismissing: boolean;
  acceptResult: AcceptResult | null;
}) {
  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="px-6 py-4 border-b border-gray-200">
        <h2 className="text-base font-bold text-gray-900 leading-snug">{email.subject}</h2>
        <div className="flex items-center gap-2 mt-1.5 text-xs text-gray-500 flex-wrap">
          <User className="w-3.5 h-3.5" />
          <span className="font-medium text-gray-700">{email.sender_name}</span>
          <span className="text-gray-400">&lt;{email.sender_email}&gt;</span>
          {email.date && (
            <>
              <span className="text-gray-300">·</span>
              <Clock className="w-3 h-3" />
              <span>{email.date}</span>
            </>
          )}
        </div>

        {/* Attachments */}
        {email.attachments.length > 0 && (
          <div className="flex flex-wrap gap-2 mt-3">
            {email.attachments.map((a, i) => (
              <span
                key={i}
                className="inline-flex items-center gap-1.5 text-xs bg-indigo-50 text-indigo-700 border border-indigo-200 px-2.5 py-1 rounded-lg"
              >
                <Paperclip className="w-3 h-3" />
                {a.filename}
                {a.size_bytes > 0 && (
                  <span className="text-indigo-400">({fileSizeLabel(a.size_bytes)})</span>
                )}
              </span>
            ))}
          </div>
        )}
      </div>

      {/* Body */}
      <div className="flex-1 overflow-y-auto px-6 py-4">
        {email.already_candidate && (
          <div className="mb-4 flex items-center gap-2 bg-blue-50 border border-blue-200 text-blue-700 text-xs rounded-xl px-4 py-2.5">
            <AlertTriangle className="w-4 h-4 flex-shrink-0" />
            A candidate with this email address already exists in the system. Accepting will return an error.
          </div>
        )}

        <p className="text-sm text-gray-700 leading-relaxed whitespace-pre-wrap font-sans">
          {email.body_full || email.body_preview || "(No body text)"}
        </p>
      </div>

      {/* Action result banner */}
      {acceptResult && (
        <div className={`mx-6 mb-3 rounded-xl px-4 py-3 text-sm ${
          acceptResult.success
            ? "bg-green-50 border border-green-200 text-green-800"
            : "bg-red-50 border border-red-200 text-red-800"
        }`}>
          {acceptResult.success ? (
            <div>
              <p className="font-semibold flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4" />
                Candidate created: {acceptResult.candidate_name}
              </p>
              <div className="flex flex-wrap gap-2 mt-2 text-xs">
                {acceptResult.department && (
                  <span className="bg-green-100 text-green-700 px-2 py-0.5 rounded">{acceptResult.department}</span>
                )}
                {(acceptResult.experience_years ?? 0) > 0 && (
                  <span className="bg-green-100 text-green-700 px-2 py-0.5 rounded">{acceptResult.experience_years}y exp</span>
                )}
                {(acceptResult.skills || []).slice(0, 4).map(s => (
                  <span key={s} className="bg-green-100 text-green-700 px-2 py-0.5 rounded">{s}</span>
                ))}
              </div>
              {acceptResult.candidate_id && (
                <Link
                  href={`/candidates/${acceptResult.candidate_id}`}
                  className="mt-2 inline-flex items-center gap-1 text-xs text-green-700 underline underline-offset-2"
                >
                  View candidate profile <ChevronRight className="w-3 h-3" />
                </Link>
              )}
            </div>
          ) : (
            <p className="flex items-center gap-1.5">
              <XCircle className="w-4 h-4" />
              {acceptResult.message || acceptResult.error}
            </p>
          )}
        </div>
      )}

      {/* Action buttons */}
      <div className="px-6 pb-5 flex gap-3">
        <Button
          className="flex-1 bg-green-600 hover:bg-green-700 border-green-600"
          onClick={onAccept}
          loading={accepting}
          disabled={dismissing || !!acceptResult?.success}
        >
          <CheckCircle2 className="w-4 h-4 mr-1.5" />
          Accept — Create Candidate
        </Button>
        <Button
          variant="outline"
          className="flex-1 text-red-600 border-red-200 hover:bg-red-50"
          onClick={onDismiss}
          loading={dismissing}
          disabled={accepting || !!acceptResult?.success}
        >
          <XCircle className="w-4 h-4 mr-1.5" />
          Dismiss
        </Button>
      </div>
    </div>
  );
}

// ── Page ───────────────────────────────────────────────────────────────────────

export default function GmailInboxPage() {
  const [emails, setEmails] = useState<InboxEmail[]>([]);
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState<InboxEmail | null>(null);
  const [dismissed, setDismissed] = useState<Set<string>>(new Set());
  const [accepted, setAccepted] = useState<Set<string>>(new Set());
  const [accepting, setAccepting] = useState(false);
  const [dismissing, setDismissing] = useState(false);
  const [acceptResult, setAcceptResult] = useState<AcceptResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await gmailApi.inbox();
      const list: InboxEmail[] = res.data.emails || [];
      setEmails(list);
      if (res.data.error) setError(res.data.error);
      // Auto-select first visible email
      const first = list.find(e => !dismissed.has(e.message_id) && !accepted.has(e.message_id));
      if (first && !selected) setSelected(first);
    } finally {
      setLoading(false);
    }
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => { load(); }, [load]);

  async function handleAccept() {
    if (!selected) return;
    setAccepting(true);
    setAcceptResult(null);
    try {
      const res = await gmailApi.acceptEmail(selected.message_id);
      const result: AcceptResult = res.data;
      setAcceptResult(result);
      if (result.success) {
        setAccepted(prev => new Set([...prev, selected.message_id]));
        // Move to next email after a short delay
        setTimeout(() => {
          const remaining = emails.filter(
            e => e.message_id !== selected.message_id
              && !dismissed.has(e.message_id)
              && !accepted.has(e.message_id)
          );
          setSelected(remaining[0] || null);
          setAcceptResult(null);
        }, 2500);
      }
    } catch (e: unknown) {
      const err = e as { response?: { data?: { detail?: string } } };
      setAcceptResult({ error: err?.response?.data?.detail || "Failed to accept email" });
    } finally {
      setAccepting(false);
    }
  }

  async function handleDismiss() {
    if (!selected) return;
    setDismissing(true);
    try {
      await gmailApi.dismissEmail(selected.message_id);
      setDismissed(prev => new Set([...prev, selected.message_id]));
      const remaining = emails.filter(
        e => e.message_id !== selected.message_id
          && !dismissed.has(e.message_id)
          && !accepted.has(e.message_id)
      );
      setSelected(remaining[0] || null);
      setAcceptResult(null);
    } finally {
      setDismissing(false);
    }
  }

  const visibleEmails = emails.filter(
    e => !dismissed.has(e.message_id) && !accepted.has(e.message_id)
  );

  return (
    <div className="flex flex-col h-screen">
      <Header
        title="Gmail Inbox"
        subtitle={loading ? "Loading…" : `${visibleEmails.length} email${visibleEmails.length !== 1 ? "s" : ""} to review`}
      />

      {error && (
        <div className="mx-6 mt-4 bg-red-50 border border-red-200 text-red-700 text-sm rounded-xl px-4 py-3 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 flex-shrink-0" /> {error}
        </div>
      )}

      <div className="flex flex-1 overflow-hidden">
        {/* ── Left: email list ───────────────────────────────────────────── */}
        <div className="w-80 flex-shrink-0 border-r border-gray-200 flex flex-col overflow-hidden">
          {/* Toolbar */}
          <div className="px-4 py-2.5 border-b border-gray-100 flex items-center justify-between">
            <span className="text-xs font-semibold text-gray-500">
              {visibleEmails.length} remaining
            </span>
            <button
              onClick={load}
              disabled={loading}
              className="text-gray-400 hover:text-gray-700 p-1 rounded transition-colors"
              title="Refresh"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
            </button>
          </div>

          {/* List */}
          <div className="flex-1 overflow-y-auto">
            {loading ? (
              Array.from({ length: 6 }).map((_, i) => (
                <div key={i} className="px-4 py-3.5 border-b border-gray-100">
                  <div className="flex gap-3">
                    <div className="w-8 h-8 rounded-full bg-gray-100 animate-pulse flex-shrink-0" />
                    <div className="flex-1 space-y-1.5">
                      <div className="h-3 bg-gray-100 rounded animate-pulse w-3/4" />
                      <div className="h-2.5 bg-gray-100 rounded animate-pulse w-1/2" />
                      <div className="h-2 bg-gray-100 rounded animate-pulse w-full" />
                    </div>
                  </div>
                </div>
              ))
            ) : visibleEmails.length === 0 ? (
              <div className="flex flex-col items-center justify-center h-full text-gray-400 py-16 px-4 text-center">
                <Inbox className="w-10 h-10 mb-3 opacity-30" />
                <p className="text-sm font-medium">All done!</p>
                <p className="text-xs mt-1">No more emails to review.</p>
                <button onClick={load} className="mt-4 text-xs text-brand-600 underline">
                  Refresh inbox
                </button>
              </div>
            ) : (
              emails.map(email => (
                <EmailListItem
                  key={email.message_id}
                  email={email}
                  selected={selected?.message_id === email.message_id}
                  dismissed={dismissed.has(email.message_id)}
                  accepted={accepted.has(email.message_id)}
                  onClick={() => { setSelected(email); setAcceptResult(null); }}
                />
              ))
            )}
          </div>
        </div>

        {/* ── Right: preview ─────────────────────────────────────────────── */}
        <div className="flex-1 overflow-hidden">
          {!selected ? (
            <div className="flex flex-col items-center justify-center h-full text-gray-400">
              <Mail className="w-14 h-14 mb-4 opacity-20" />
              <p className="text-sm font-medium">Select an email to preview</p>
              <p className="text-xs mt-1">Click any email in the list to see its contents</p>
            </div>
          ) : (
            <EmailPreview
              email={selected}
              onAccept={handleAccept}
              onDismiss={handleDismiss}
              accepting={accepting}
              dismissing={dismissing}
              acceptResult={acceptResult}
            />
          )}
        </div>
      </div>
    </div>
  );
}
