"use client";

import { useState, useRef, useEffect } from "react";
import { agentsApi } from "@/lib/api";
import { Header } from "@/components/layout/Header";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { getDepartmentColor, getMatchScoreBg, getStatusColor } from "@/lib/utils";
import { Bot, Send, User, Lightbulb, Search } from "lucide-react";

interface Message {
  role: "user" | "assistant";
  content: string;
  data?: Record<string, unknown>;
  timestamp: Date;
}

const SUGGESTIONS = [
  "Show me backend candidates with FastAPI experience",
  "Which candidates are waiting for interview feedback?",
  "Show all shortlisted candidates",
  "How many candidates do we have by department?",
  "Show candidates rejected in the last month",
  "Who are our strongest AI/ML candidates?",
];

export default function CopilotPage() {
  const [messages, setMessages] = useState<Message[]>([
    {
      role: "assistant",
      content: "Hi! I'm the TalentFlow AI HR Copilot. I can help you find candidates, get pipeline insights, and answer recruitment questions. What would you like to know?",
      timestamp: new Date(),
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function sendMessage(text?: string) {
    const query = text || input;
    if (!query.trim()) return;

    const userMsg: Message = { role: "user", content: query, timestamp: new Date() };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setLoading(true);

    try {
      const history = messages.map((m) => ({ role: m.role, content: m.content }));
      const res = await agentsApi.copilot(query, history);
      const data = res.data;

      const assistantMsg: Message = {
        role: "assistant",
        content: data.answer || data.data_summary || "Here are the results:",
        data,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: "Sorry, I encountered an error. Please try again.",
          timestamp: new Date(),
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex flex-col h-screen">
      <Header title="HR Copilot" subtitle="AI-powered natural language recruitment assistant" />

      <div className="flex flex-1 overflow-hidden">
        {/* Chat area */}
        <div className="flex-1 flex flex-col overflow-hidden">
          <div className="flex-1 overflow-y-auto p-6 space-y-4">
            {messages.map((msg, i) => (
              <div key={i} className={`flex gap-3 ${msg.role === "user" ? "flex-row-reverse" : ""}`}>
                <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${msg.role === "user" ? "bg-brand-600" : "bg-gray-100"}`}>
                  {msg.role === "user" ? (
                    <User className="w-4 h-4 text-white" />
                  ) : (
                    <Bot className="w-4 h-4 text-gray-600" />
                  )}
                </div>

                <div className={`flex-1 max-w-2xl ${msg.role === "user" ? "items-end" : "items-start"} flex flex-col gap-2`}>
                  <div
                    className={`px-4 py-3 rounded-2xl text-sm ${
                      msg.role === "user"
                        ? "bg-brand-600 text-white rounded-tr-sm"
                        : "bg-white border border-gray-200 text-gray-800 rounded-tl-sm"
                    }`}
                  >
                    {msg.content}
                  </div>

                  {/* Candidates results */}
                  {msg.data?.candidates && (msg.data.candidates as unknown[]).length > 0 && (
                    <div className="w-full space-y-2">
                      <p className="text-xs text-gray-500 font-medium">{msg.data.total_found as number} candidate(s) found:</p>
                      {(msg.data.candidates as Record<string, unknown>[]).slice(0, 5).map((c) => (
                        <div key={c.id as number} className="bg-white border border-gray-200 rounded-xl p-3 flex items-center gap-3">
                          <div className="w-8 h-8 rounded-full bg-brand-100 flex items-center justify-center text-brand-700 font-semibold text-xs flex-shrink-0">
                            {(c.name as string)?.[0] || "?"}
                          </div>
                          <div className="flex-1 min-w-0">
                            <p className="text-sm font-medium text-gray-900">{c.name as string}</p>
                            <p className="text-xs text-gray-500 truncate">{c.ai_summary as string}</p>
                          </div>
                          <div className="flex items-center gap-2 flex-shrink-0">
                            <Badge className={getDepartmentColor(c.department as string || "Unknown")}>
                              {c.department as string || "Unknown"}
                            </Badge>
                            {c.match_score != null && (
                              <Badge className={getMatchScoreBg(c.match_score as number)}>{(c.match_score as number).toFixed(0)}%</Badge>
                            )}
                            <Badge className={getStatusColor(c.status as string)}>{(c.status as string).replace(/_/g, " ")}</Badge>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}

                  {/* Key findings */}
                  {msg.data?.key_findings && (msg.data.key_findings as string[]).length > 0 && (
                    <div className="bg-yellow-50 border border-yellow-200 rounded-xl p-3 w-full">
                      <p className="text-xs font-semibold text-yellow-700 mb-2 flex items-center gap-1">
                        <Lightbulb className="w-3.5 h-3.5" /> Key Findings
                      </p>
                      <ul className="space-y-1">
                        {(msg.data.key_findings as string[]).map((f, j) => (
                          <li key={j} className="text-xs text-yellow-800 flex gap-1.5"><span>•</span>{f}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {/* Suggested actions */}
                  {msg.data?.suggested_actions && (msg.data.suggested_actions as string[]).length > 0 && (
                    <div className="bg-blue-50 border border-blue-200 rounded-xl p-3 w-full">
                      <p className="text-xs font-semibold text-blue-700 mb-2">Suggested Actions</p>
                      <ul className="space-y-1">
                        {(msg.data.suggested_actions as string[]).map((a, j) => (
                          <li key={j} className="text-xs text-blue-800 flex gap-1.5"><span>→</span>{a}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  <p className="text-xs text-gray-400">
                    {msg.timestamp.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                  </p>
                </div>
              </div>
            ))}

            {loading && (
              <div className="flex gap-3">
                <div className="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center flex-shrink-0">
                  <Bot className="w-4 h-4 text-gray-600" />
                </div>
                <div className="bg-white border border-gray-200 rounded-2xl rounded-tl-sm px-4 py-3">
                  <div className="flex gap-1">
                    {[0, 1, 2].map((i) => (
                      <div key={i} className="w-2 h-2 rounded-full bg-gray-400 animate-bounce" style={{ animationDelay: `${i * 0.15}s` }} />
                    ))}
                  </div>
                </div>
              </div>
            )}

            <div ref={bottomRef} />
          </div>

          {/* Input */}
          <div className="p-4 border-t border-gray-200 bg-white">
            <div className="flex gap-3">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && sendMessage()}
                placeholder="Ask about candidates, pipeline, hiring metrics..."
                className="flex-1 px-4 py-3 border border-gray-300 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
                disabled={loading}
              />
              <Button onClick={() => sendMessage()} loading={loading} disabled={!input.trim()} size="lg">
                <Send className="w-4 h-4" />
              </Button>
            </div>
          </div>
        </div>

        {/* Suggestions sidebar */}
        <div className="w-64 border-l border-gray-200 bg-gray-50 p-4 hidden lg:block">
          <div className="flex items-center gap-2 mb-4">
            <Search className="w-4 h-4 text-gray-500" />
            <h3 className="text-sm font-semibold text-gray-700">Quick Queries</h3>
          </div>
          <div className="space-y-2">
            {SUGGESTIONS.map((s) => (
              <button
                key={s}
                onClick={() => sendMessage(s)}
                className="w-full text-left text-xs text-gray-600 hover:text-brand-700 hover:bg-brand-50 p-2.5 rounded-lg transition-colors border border-transparent hover:border-brand-200"
                disabled={loading}
              >
                {s}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
