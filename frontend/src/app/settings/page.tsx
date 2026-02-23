"use client";

import { useEffect, useState } from "react";
import { Play, RefreshCw, CheckCircle, XCircle, Clock } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { fetchSources, fetchStats, triggerScrape, updateSource } from "@/lib/api";
import { formatRelativeTime, cn } from "@/lib/utils";
import type { Source } from "@/types";

interface Stats {
  total_jobs: number;
  active_jobs: number;
  jobs_added_today: number;
  total_companies: number;
}

export default function SettingsPage() {
  const [sources, setSources] = useState<Source[]>([]);
  const [stats, setStats] = useState<Stats | null>(null);
  const [loading, setLoading] = useState(true);
  const [triggering, setTriggering] = useState<number | null>(null);

  useEffect(() => {
    Promise.all([fetchSources(), fetchStats()])
      .then(([srcs, st]) => {
        setSources(srcs as Source[]);
        setStats(st as Stats);
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  async function handleToggle(source: Source) {
    const updated = await updateSource(source.id, { is_enabled: !source.is_enabled });
    setSources((prev) => prev.map((s) => (s.id === source.id ? (updated as Source) : s)));
  }

  async function handleRun(sourceId: number) {
    setTriggering(sourceId);
    try {
      await triggerScrape(sourceId);
    } finally {
      setTriggering(null);
    }
  }

  function statusIcon(status: string) {
    switch (status) {
      case "ok":
        return <CheckCircle className="h-4 w-4 text-green-500" />;
      case "error":
        return <XCircle className="h-4 w-4 text-red-500" />;
      case "running":
        return <RefreshCw className="h-4 w-4 text-blue-500 animate-spin" />;
      default:
        return <Clock className="h-4 w-4 text-muted-foreground" />;
    }
  }

  return (
    <div className="max-w-4xl mx-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-bold">Settings</h1>
        <p className="text-muted-foreground text-sm">Manage sources, view system health</p>
      </div>

      {/* Stats */}
      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
          {[
            { label: "Total Jobs", value: stats.total_jobs.toLocaleString() },
            { label: "Active Jobs", value: stats.active_jobs.toLocaleString() },
            { label: "Added Today", value: stats.jobs_added_today.toLocaleString() },
            { label: "Companies", value: stats.total_companies.toLocaleString() },
          ].map(({ label, value }) => (
            <div key={label} className="bg-card border border-border rounded-lg p-4">
              <p className="text-2xl font-bold">{value}</p>
              <p className="text-xs text-muted-foreground">{label}</p>
            </div>
          ))}
        </div>
      )}

      {/* Sources table */}
      <div className="bg-card border border-border rounded-lg overflow-hidden">
        <div className="px-4 py-3 border-b border-border">
          <h2 className="font-semibold">Data Sources</h2>
        </div>
        <table className="w-full text-sm">
          <thead className="bg-muted/50">
            <tr>
              <th className="text-left px-4 py-3 font-semibold">Source</th>
              <th className="text-left px-4 py-3 font-semibold">Status</th>
              <th className="text-left px-4 py-3 font-semibold">Last Run</th>
              <th className="text-right px-4 py-3 font-semibold">Jobs Found</th>
              <th className="text-center px-4 py-3 font-semibold">Enabled</th>
              <th className="text-center px-4 py-3 font-semibold">Actions</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td colSpan={6} className="text-center py-12 text-muted-foreground">
                  Loading...
                </td>
              </tr>
            ) : sources.length === 0 ? (
              <tr>
                <td colSpan={6} className="text-center py-12 text-muted-foreground">
                  No sources configured. Run migrations and seed companies first.
                </td>
              </tr>
            ) : (
              sources.map((source) => (
                <tr key={source.id} className="border-t border-border">
                  <td className="px-4 py-3">
                    <div className="font-medium capitalize">{source.name}</div>
                    <div className="text-xs text-muted-foreground">
                      Every {source.scrape_interval_minutes}m
                    </div>
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2">
                      {statusIcon(source.last_run_status)}
                      <span className="capitalize text-xs">{source.last_run_status}</span>
                    </div>
                    {source.last_error_message && (
                      <p className="text-xs text-red-500 mt-1 max-w-48 truncate">
                        {source.last_error_message}
                      </p>
                    )}
                    {source.consecutive_failures > 0 && (
                      <Badge variant="destructive" className="text-xs mt-1">
                        {source.consecutive_failures} failures
                      </Badge>
                    )}
                  </td>
                  <td className="px-4 py-3 text-muted-foreground text-xs">
                    {source.last_run_at ? formatRelativeTime(source.last_run_at) : "Never"}
                  </td>
                  <td className="px-4 py-3 text-right">{source.last_run_jobs_found}</td>
                  <td className="px-4 py-3 text-center">
                    <button
                      onClick={() => handleToggle(source)}
                      className={cn(
                        "relative inline-flex h-5 w-9 items-center rounded-full transition-colors",
                        source.is_enabled ? "bg-primary" : "bg-muted"
                      )}
                    >
                      <span
                        className={cn(
                          "inline-block h-3.5 w-3.5 transform rounded-full bg-white transition-transform",
                          source.is_enabled ? "translate-x-4" : "translate-x-1"
                        )}
                      />
                    </button>
                  </td>
                  <td className="px-4 py-3 text-center">
                    <Button
                      size="sm"
                      variant="outline"
                      disabled={triggering === source.id || !source.is_enabled}
                      onClick={() => handleRun(source.id)}
                    >
                      {triggering === source.id ? (
                        <RefreshCw className="h-3 w-3 animate-spin" />
                      ) : (
                        <Play className="h-3 w-3" />
                      )}
                    </Button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Config note */}
      <div className="mt-6 bg-muted/50 border border-border rounded-lg p-4">
        <h3 className="font-semibold text-sm mb-2">Configuration</h3>
        <p className="text-sm text-muted-foreground">
          Edit <code className="bg-muted px-1 rounded text-xs">config/profile.yaml</code> to add companies,
          configure keywords, and adjust scrape intervals. Restart the backend to apply changes.
        </p>
      </div>
    </div>
  );
}
