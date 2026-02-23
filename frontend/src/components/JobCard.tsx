"use client";

import { ExternalLink, MapPin } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { formatRelativeTime, formatSalary, STATUS_COLORS, cn } from "@/lib/utils";
import { createApplication } from "@/lib/api";
import type { Job } from "@/types";
import { useState } from "react";
import { motion } from "framer-motion";

interface JobCardProps {
  job: Job;
  onClick?: () => void;
  onStatusChange?: (jobId: number, status: string) => void;
}

function ScoreBadge({ score }: { score: number }) {
  const cls =
    score >= 80
      ? "bg-emerald-500/15 text-emerald-400 border border-emerald-500/30 shadow-[0_0_8px_hsl(152_76%_55%/0.35)]"
      : score >= 60
      ? "bg-amber-500/15 text-amber-400 border border-amber-500/25 shadow-[0_0_8px_hsl(38_92%_50%/0.25)]"
      : "bg-white/5 text-muted-foreground border border-white/8";
  return (
    <span className={`text-xs font-semibold px-1.5 py-0.5 rounded ${cls}`}>
      {score}
    </span>
  );
}

export const cardVariants = {
  hidden: { opacity: 0, y: 10 },
  show: { opacity: 1, y: 0, transition: { duration: 0.18 } },
  exit: { opacity: 0, y: -6, transition: { duration: 0.12 } },
};

export function JobCard({ job, onClick, onStatusChange }: JobCardProps) {
  const [appStatus, setAppStatus] = useState(job.application_status);
  const [loading, setLoading] = useState(false);

  async function handleSave() {
    setLoading(true);
    try {
      if (!appStatus) {
        await createApplication(job.id, "saved");
        setAppStatus("saved");
        onStatusChange?.(job.id, "saved");
      }
    } finally {
      setLoading(false);
    }
  }

  async function handleMarkApplied() {
    setLoading(true);
    try {
      if (!appStatus) {
        await createApplication(job.id, "applied");
        setAppStatus("applied");
        onStatusChange?.(job.id, "applied");
      }
    } finally {
      setLoading(false);
    }
  }

  function handleIgnore() {
    createApplication(job.id, "ignored").then(() => {
      setAppStatus("ignored");
      onStatusChange?.(job.id, "ignored");
    });
  }

  const salary = formatSalary(job.salary_min, job.salary_max, job.salary_currency);

  return (
    <motion.div
      variants={cardVariants}
      className={cn(
        "group bg-card/60 backdrop-blur-sm border border-white/5 rounded-xl p-4",
        "hover:border-primary/25 hover:shadow-[0_0_24px_hsl(239_84%_67%/0.08)]",
        "transition-all duration-300 cursor-pointer",
        appStatus === "ignored" && "opacity-40"
      )}
    >
      <div className="flex items-start justify-between gap-4">
        <div className="flex-1 min-w-0" onClick={onClick}>
          {/* Header */}
          <div className="flex items-center gap-2 mb-1">
            <span className="font-semibold text-foreground/90 truncate">{job.company.name}</span>
            <div className="ml-auto flex items-center gap-2 flex-shrink-0">
              {job.relevance_score !== null && <ScoreBadge score={job.relevance_score} />}
              <span className="text-xs text-muted-foreground">
                {formatRelativeTime(job.first_seen_at)}
              </span>
            </div>
          </div>

          {/* Title */}
          <h3 className="font-medium text-lg leading-tight mb-2">{job.title}</h3>

          {/* Location + Source */}
          <div className="flex items-center gap-2 text-sm text-muted-foreground">
            <MapPin className="h-3 w-3 flex-shrink-0" />
            <span className="truncate">{job.location_raw || "Location not specified"}</span>
            {job.remote_ok && (
              <Badge variant="outline" className="text-xs border-white/10">Remote OK</Badge>
            )}
            <span className="mx-1 opacity-40">·</span>
            <span className="bg-white/5 text-xs px-2 py-0.5 rounded-full capitalize flex-shrink-0">
              {job.source_name}
            </span>
          </div>

          {salary && <p className="text-xs text-muted-foreground mt-2">{salary}</p>}
        </div>
      </div>

      {/* Action bar */}
      <div className="flex items-center gap-2 mt-3 pt-3 border-t border-white/5">
        {appStatus ? (
          <Badge className={cn("text-xs", STATUS_COLORS[appStatus])}>
            {appStatus.charAt(0).toUpperCase() + appStatus.slice(1)}
          </Badge>
        ) : (
          <>
            <Button size="sm" variant="ghost" className="hover:bg-white/5" onClick={handleSave} disabled={loading}>
              Save
            </Button>
            <Button size="sm" variant="ghost" className="hover:bg-white/5" onClick={handleMarkApplied} disabled={loading}>
              Applied
            </Button>
            <Button size="sm" variant="ghost" className="hover:bg-white/5 text-muted-foreground" onClick={handleIgnore} disabled={loading}>
              Ignore
            </Button>
          </>
        )}
        <div className="flex-1" />
        <Button size="sm" variant="outline" className="border-white/10 hover:bg-white/5 hover:border-primary/30" asChild>
          <a href={job.apply_url || job.url} target="_blank" rel="noopener noreferrer">
            Apply <ExternalLink className="h-3 w-3" />
          </a>
        </Button>
      </div>
    </motion.div>
  );
}
