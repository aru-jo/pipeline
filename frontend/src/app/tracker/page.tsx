"use client";

import { useEffect, useState } from "react";
import { ExternalLink, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { fetchApplications, updateApplication, deleteApplication } from "@/lib/api";
import { cn, formatRelativeTime, STATUS_COLORS } from "@/lib/utils";
import type { Application, ApplicationStatus } from "@/types";

const COLUMNS: { status: ApplicationStatus; label: string; accent: string }[] = [
  { status: "saved", label: "Saved", accent: "border-t-blue-500/50" },
  { status: "applied", label: "Applied", accent: "border-t-indigo-500/50" },
  { status: "interviewing", label: "Interviewing", accent: "border-t-violet-500/50" },
  { status: "offer", label: "Offer", accent: "border-t-emerald-500/50" },
  { status: "rejected", label: "Rejected", accent: "border-t-red-500/40" },
];

export default function TrackerPage() {
  const [applications, setApplications] = useState<Application[]>([]);
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState<Application | null>(null);
  const [notes, setNotes] = useState("");
  const [savingNotes, setSavingNotes] = useState(false);

  useEffect(() => {
    fetchApplications()
      .then((data) => setApplications(data as Application[]))
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  async function moveCard(appId: number, newStatus: ApplicationStatus) {
    setApplications((prev) =>
      prev.map((a) => (a.id === appId ? { ...a, status: newStatus } : a))
    );
    await updateApplication(appId, { status: newStatus });
  }

  async function saveNotes() {
    if (!selected) return;
    setSavingNotes(true);
    await updateApplication(selected.id, { notes });
    setApplications((prev) =>
      prev.map((a) => (a.id === selected.id ? { ...a, notes } : a))
    );
    setSavingNotes(false);
  }

  async function handleDelete(appId: number) {
    await deleteApplication(appId);
    setApplications((prev) => prev.filter((a) => a.id !== appId));
    if (selected?.id === appId) setSelected(null);
  }

  function openDetail(app: Application) {
    setSelected(app);
    setNotes(app.notes ?? "");
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <p className="text-muted-foreground">Loading applications...</p>
      </div>
    );
  }

  return (
    <div className="max-w-full">
      <div className="mb-6">
        <h1 className="text-2xl font-bold">Application Tracker</h1>
        <p className="text-muted-foreground text-sm">{applications.length} applications tracked</p>
      </div>

      {/* Kanban board */}
      <div className="flex gap-4 overflow-x-auto pb-4">
        {COLUMNS.map((col) => {
          const cards = applications.filter((a) => a.status === col.status);
          return (
            <div key={col.status} className={cn("flex-shrink-0 w-72 bg-card/40 backdrop-blur-sm border border-white/5 border-t-2 rounded-xl p-3", col.accent)}>
              <div className="flex items-center justify-between mb-3">
                <h3 className="font-semibold text-sm">{col.label}</h3>
                <Badge variant="secondary" className="text-xs bg-white/5 border border-white/8">
                  {cards.length}
                </Badge>
              </div>
              <div className="space-y-2 min-h-24">
                {cards.map((app) => (
                  <KanbanCard
                    key={app.id}
                    app={app}
                    statuses={COLUMNS.map((c) => c.status)}
                    onMove={moveCard}
                    onOpen={openDetail}
                    onDelete={handleDelete}
                  />
                ))}
              </div>
            </div>
          );
        })}
      </div>

      {/* Detail panel */}
      {selected && (
        <div className="fixed inset-0 z-50 flex">
          <div className="flex-1 bg-black/60 backdrop-blur-sm" onClick={() => setSelected(null)} />
          <div className="w-full max-w-md bg-card/95 backdrop-blur-xl border-l border-white/5 overflow-y-auto p-6">
            <div className="flex items-center justify-between mb-4">
              <Button variant="ghost" size="sm" onClick={() => setSelected(null)}>
                ← Back
              </Button>
              <Badge className={STATUS_COLORS[selected.status]}>
                {selected.status.charAt(0).toUpperCase() + selected.status.slice(1)}
              </Badge>
            </div>

            <div className="mb-4">
              <p className="font-semibold">{selected.job_title || `Job #${selected.job_id}`}</p>
              <p className="text-sm text-muted-foreground">{selected.company_name}</p>
              <p className="text-sm text-muted-foreground mt-1">
                Tracked {formatRelativeTime(selected.created_at)}
              </p>
            </div>

            {/* Move status */}
            <div className="mb-4">
              <p className="text-xs font-semibold text-muted-foreground mb-2 uppercase">Move to</p>
              <div className="flex flex-wrap gap-2">
                {COLUMNS.filter((c) => c.status !== selected.status).map((c) => (
                  <Button
                    key={c.status}
                    size="sm"
                    variant="outline"
                    onClick={() => {
                      moveCard(selected.id, c.status);
                      setSelected((s) => s && { ...s, status: c.status });
                    }}
                  >
                    {c.label}
                  </Button>
                ))}
              </div>
            </div>

            {/* Notes */}
            <div className="mb-4">
              <label className="text-xs font-semibold text-muted-foreground uppercase block mb-2">
                Notes
              </label>
              <textarea
                className="w-full border border-white/10 bg-white/3 rounded-lg p-3 text-sm min-h-32 focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary/30"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Add notes..."
              />
              <Button size="sm" className="mt-2" onClick={saveNotes} disabled={savingNotes}>
                {savingNotes ? "Saving..." : "Save notes"}
              </Button>
            </div>

            {/* Timeline */}
            {selected.events.length > 0 && (
              <div>
                <p className="text-xs font-semibold text-muted-foreground uppercase mb-2">Timeline</p>
                <div className="space-y-2">
                  {selected.events.map((e) => (
                    <div key={e.id} className="flex items-start gap-2 text-sm">
                      <div className="w-2 h-2 rounded-full bg-primary mt-1.5 flex-shrink-0" />
                      <div>
                        <span>{e.from_status ? `${e.from_status.charAt(0).toUpperCase() + e.from_status.slice(1)} → ` : ""}{e.to_status.charAt(0).toUpperCase() + e.to_status.slice(1)}</span>
                        <span className="text-muted-foreground ml-2 text-xs">
                          {formatRelativeTime(e.created_at)}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function KanbanCard({
  app,
  statuses,
  onMove,
  onOpen,
  onDelete,
}: {
  app: Application;
  statuses: ApplicationStatus[];
  onMove: (id: number, s: ApplicationStatus) => void;
  onOpen: (app: Application) => void;
  onDelete: (id: number) => void;
}) {
  return (
    <div
      className="bg-card border border-border rounded-lg p-3 cursor-pointer hover:shadow-sm transition-shadow"
      onClick={() => onOpen(app)}
    >
      <p className="text-xs text-muted-foreground font-medium truncate">{app.company_name}</p>
      <p className="text-sm font-medium truncate">{app.job_title || `Job #${app.job_id}`}</p>
      <p className="text-xs text-muted-foreground mt-1">{formatRelativeTime(app.updated_at)}</p>
      <div className="flex items-center justify-end gap-1 mt-2" onClick={(e) => e.stopPropagation()}>
        <Button
          size="icon"
          variant="ghost"
          className="h-6 w-6"
          onClick={() => onDelete(app.id)}
        >
          <Trash2 className="h-3 w-3 text-destructive" />
        </Button>
      </div>
    </div>
  );
}
