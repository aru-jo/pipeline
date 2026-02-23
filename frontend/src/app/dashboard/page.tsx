"use client";

import { Suspense, useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Bell, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { JobCard, cardVariants } from "@/components/JobCard";
import { JobFilters, type FilterState } from "@/components/JobFilters";
import { useSSE } from "@/hooks/useSSE";
import { toast } from "@/hooks/use-toast";
import { fetchJobs } from "@/lib/api";
import type { Job, JobListResponse, SSEEvent } from "@/types";
import { motion, AnimatePresence } from "framer-motion";
import DOMPurify from "isomorphic-dompurify";

const DEFAULT_FILTERS: FilterState = {
  q: "",
  location: "",
  source: [],
  since_days: null,
  active_only: true,
  relevant_only: true,
  min_score: null,
  sort_by: "newest",
};

export default function DashboardPage() {
  return (
    <Suspense>
      <Dashboard />
    </Suspense>
  );
}

function Dashboard() {
  const searchParams = useSearchParams();
  const [filters, setFilters] = useState<FilterState>({
    ...DEFAULT_FILTERS,
    q: searchParams.get("q") ?? "",
  });
  const [jobs, setJobs] = useState<Job[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(0);
  const [loading, setLoading] = useState(false);
  const [newJobCount, setNewJobCount] = useState(0);
  const [selectedJob, setSelectedJob] = useState<Job | null>(null);

  async function loadJobs(p = 1, reset = false) {
    setLoading(true);
    try {
      const params: Record<string, unknown> = {
        page: p,
        page_size: 25,
        active_only: filters.active_only,
      };
      if (filters.relevant_only) params.matches_keywords = true;
      if (filters.q) params.q = filters.q;
      if (filters.location) params.location = [filters.location];
      if (filters.source.length) params.source = filters.source;
      if (filters.since_days) params.since_days = filters.since_days;
      if (filters.min_score !== null) params.min_score = filters.min_score;
      params.sort_by = filters.sort_by;

      const data = (await fetchJobs(params)) as JobListResponse;
      if (reset || p === 1) {
        setJobs(data.items);
      } else {
        setJobs((prev) => [...prev, ...data.items]);
      }
      setTotal(data.total);
      setPage(data.page);
      setPages(data.pages);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  }

  // Reload when filters change
  useEffect(() => {
    loadJobs(1, true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filters]);

  const handleSSE = useCallback((event: SSEEvent) => {
    if (event.type === "new_job") {
      setNewJobCount((c) => c + 1);
      toast({
        title: "New job posted",
        description: `${event.title} at ${event.company}`,
      });
    }
  }, []);

  useSSE(handleSSE);

  function handleRefresh() {
    setNewJobCount(0);
    loadJobs(1, true);
  }

  return (
    <div className="max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <div>
          <h1 className="text-2xl font-bold">Job Board</h1>
          <p className="text-muted-foreground text-sm">{total.toLocaleString()} jobs found</p>
        </div>
        <div className="flex items-center gap-3">
          {newJobCount > 0 && (
            <Button variant="outline" size="sm" onClick={handleRefresh} className="gap-2">
              <Bell className="h-4 w-4 text-blue-500" />
              {newJobCount} new {newJobCount === 1 ? "job" : "jobs"}
            </Button>
          )}
          <Button variant="outline" size="sm" onClick={handleRefresh} disabled={loading}>
            <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
          </Button>
        </div>
      </div>

      {/* Gradient accent line */}
      <div className="h-px bg-gradient-to-r from-primary/50 via-violet-500/20 to-transparent mb-6" />

      <div className="flex gap-6">
        {/* Filters sidebar */}
        <div className="w-72 flex-shrink-0">
          <JobFilters filters={filters} onChange={setFilters} />
        </div>

        {/* Job list */}
        <div className="flex-1 min-w-0">
          {loading && jobs.length === 0 ? (
            <div className="flex items-center justify-center h-64">
              <RefreshCw className="h-8 w-8 animate-spin text-muted-foreground" />
            </div>
          ) : jobs.length === 0 ? (
            <div className="flex flex-col items-center justify-center h-64 text-muted-foreground">
              <p className="text-lg font-medium">No jobs found</p>
              <p className="text-sm">Try adjusting your filters</p>
            </div>
          ) : (
            <motion.div
              className="space-y-3"
              initial="hidden"
              animate="show"
              variants={{ show: { transition: { staggerChildren: 0.04 } } }}
            >
              <AnimatePresence>
              {jobs.map((job) => (
                <JobCard
                  key={job.id}
                  job={job}
                  onClick={() => setSelectedJob(job)}
                  onStatusChange={(id, status) => {
                    setJobs((prev) =>
                      prev.map((j) => (j.id === id ? { ...j, application_status: status } : j))
                    );
                  }}
                />
              ))}
              </AnimatePresence>

              {/* Pagination */}
              {page < pages && (
                <div className="flex justify-center pt-4">
                  <Button
                    variant="outline"
                    className="border-white/10 hover:bg-white/5"
                    onClick={() => loadJobs(page + 1)}
                    disabled={loading}
                  >
                    {loading ? "Loading..." : `Load more (${total - jobs.length} remaining)`}
                  </Button>
                </div>
              )}
            </motion.div>
          )}
        </div>
      </div>

      {/* Job detail slide-over */}
      {selectedJob && (
        <div className="fixed inset-0 z-50 flex">
          <div className="flex-1 bg-black/60 backdrop-blur-sm" onClick={() => setSelectedJob(null)} />
          <div className="w-full max-w-2xl bg-card/95 backdrop-blur-xl border-l border-white/5 overflow-y-auto p-6">
            <Button variant="ghost" size="sm" className="mb-4" onClick={() => setSelectedJob(null)}>
              ← Back
            </Button>
            <h2 className="text-xl font-bold mb-1">{selectedJob.title}</h2>
            <p className="text-muted-foreground mb-4">
              {selectedJob.company.name} · {selectedJob.location_raw}
            </p>
            {selectedJob.description_html ? (
              <div
                className="prose prose-sm max-w-none"
                dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(selectedJob.description_html) }}
              />
            ) : (
              <p className="text-muted-foreground">No description available</p>
            )}
            <div className="sticky bottom-0 bg-card/95 backdrop-blur-xl pt-4 border-t border-white/5 mt-6">
              <Button asChild className="w-full">
                <a href={selectedJob.apply_url || selectedJob.url} target="_blank" rel="noopener noreferrer">
                  Apply Now →
                </a>
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
