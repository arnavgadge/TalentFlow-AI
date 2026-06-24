"use client";

import { useEffect, useState } from "react";
import { dashboardApi } from "@/lib/api";
import { Header } from "@/components/layout/Header";
import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { formatDateTime } from "@/lib/utils";
import type { AuditLog } from "@/types";
import { Shield, Clock } from "lucide-react";

const ACTION_COLORS: Record<string, string> = {
  resume_view: "bg-blue-100 text-blue-800",
  resume_upload: "bg-green-100 text-green-800",
  candidate_status_update: "bg-yellow-100 text-yellow-800",
  interview_scheduled: "bg-purple-100 text-purple-800",
  user_login: "bg-gray-100 text-gray-800",
  user_register: "bg-indigo-100 text-indigo-800",
  job_created: "bg-cyan-100 text-cyan-800",
  candidate_screened: "bg-orange-100 text-orange-800",
};

export default function AuditPage() {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    dashboardApi.auditLogs(100).then((res) => { setLogs(res.data.logs); }).finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <Header title="Audit Logs" subtitle="Security and access audit trail" />
      <div className="p-6">
        <Card>
          <div className="px-4 py-3 border-b border-gray-100 flex items-center gap-2">
            <Shield className="w-4 h-4 text-gray-500" />
            <span className="text-sm font-medium text-gray-700">{logs.length} log entries</span>
          </div>
          <div className="divide-y divide-gray-100">
            {loading ? (
              Array.from({ length: 10 }).map((_, i) => (
                <div key={i} className="px-4 py-3 flex gap-4">
                  <div className="h-4 w-32 bg-gray-100 rounded animate-pulse" />
                  <div className="h-4 w-24 bg-gray-100 rounded animate-pulse" />
                  <div className="h-4 flex-1 bg-gray-100 rounded animate-pulse" />
                </div>
              ))
            ) : logs.length === 0 ? (
              <div className="px-4 py-12 text-center text-gray-400 text-sm">No audit logs found</div>
            ) : (
              logs.map((log) => (
                <div key={log.id} className="px-4 py-3 flex items-start gap-4 text-sm hover:bg-gray-50">
                  <div className="flex items-center gap-1.5 text-xs text-gray-400 min-w-[160px] flex-shrink-0">
                    <Clock className="w-3 h-3" />
                    {formatDateTime(log.timestamp)}
                  </div>
                  <Badge className={ACTION_COLORS[log.action] || "bg-gray-100 text-gray-700"}>
                    {log.action.replace(/_/g, " ")}
                  </Badge>
                  <div className="flex-1 min-w-0">
                    {log.resource_type && (
                      <span className="text-gray-600">
                        {log.resource_type} #{log.resource_id}
                      </span>
                    )}
                    {log.details && Object.keys(log.details).length > 0 && (
                      <span className="text-xs text-gray-400 ml-2">
                        {JSON.stringify(log.details).slice(0, 80)}
                      </span>
                    )}
                  </div>
                  <span className="text-xs text-gray-400 flex-shrink-0">User #{log.user_id}</span>
                </div>
              ))
            )}
          </div>
        </Card>
      </div>
    </div>
  );
}
