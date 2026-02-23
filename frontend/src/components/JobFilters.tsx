"use client";

import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Search, X } from "lucide-react";

export interface FilterState {
  q: string;
  location: string;
  source: string[];
  since_days: number | null;
  active_only: boolean;
  relevant_only: boolean;
  min_score: number | null;
  sort_by: "newest" | "score";
}

interface JobFiltersProps {
  filters: FilterState;
  onChange: (f: FilterState) => void;
}

const SOURCES = ["greenhouse", "lever", "google", "microsoft", "meta", "workday", "linkedin", "naukri"];

const SCORE_OPTIONS: { label: string; value: number | null }[] = [
  { label: "Any", value: null },
  { label: "50+", value: 50 },
  { label: "70+", value: 70 },
  { label: "80+", value: 80 },
];

function ToggleChip({
  active,
  onClick,
  children,
}: {
  active: boolean;
  onClick: () => void;
  children: React.ReactNode;
}) {
  return (
    <button
      onClick={onClick}
      className={`px-3 py-1 rounded-full text-xs font-medium border transition-all duration-150 ${
        active
          ? "bg-primary/15 text-primary border-primary/30 shadow-[0_0_8px_hsl(239_84%_67%/0.15)]"
          : "bg-white/4 text-muted-foreground border-white/8 hover:bg-white/8 hover:text-foreground"
      }`}
    >
      {children}
    </button>
  );
}

export function JobFilters({ filters, onChange }: JobFiltersProps) {
  function toggleSource(val: string) {
    const next = filters.source.includes(val)
      ? filters.source.filter((s) => s !== val)
      : [...filters.source, val];
    onChange({ ...filters, source: next });
  }

  function selectScore(value: number | null) {
    // When a numeric score filter is chosen, turn off keyword-only filter
    // since the score filter supersedes it.
    const relevant_only = value === null ? filters.relevant_only : false;
    onChange({ ...filters, min_score: value, relevant_only });
  }

  function reset() {
    onChange({
      q: "",
      location: "",
      source: [],
      since_days: null,
      active_only: true,
      relevant_only: true,
      min_score: null,
      sort_by: "newest",
    });
  }

  return (
    <div className="space-y-4 p-4 bg-card/40 backdrop-blur-md border border-white/5 rounded-xl">
      {/* Search */}
      <div className="relative">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
        <Input
          placeholder="Search jobs..."
          className="pl-9"
          value={filters.q}
          onChange={(e) => onChange({ ...filters, q: e.target.value })}
        />
      </div>

      {/* Location */}
      <div>
        <p className="text-xs font-medium text-muted-foreground/70 mb-2">Location</p>
        <Input
          placeholder="e.g. Pune, Remote India, Seattle"
          value={filters.location}
          onChange={(e) => onChange({ ...filters, location: e.target.value })}
        />
      </div>

      {/* Relevant roles toggle */}
      <div>
        <p className="text-xs font-medium text-muted-foreground/70 mb-2">Role match</p>
        <ToggleChip
          active={filters.relevant_only}
          onClick={() => onChange({ ...filters, relevant_only: !filters.relevant_only })}
        >
          Relevant roles only
        </ToggleChip>
      </div>

      {/* AI Score filter */}
      <div>
        <p className="text-xs font-medium text-muted-foreground/70 mb-2">AI Score</p>
        <div className="flex gap-2 flex-wrap">
          {SCORE_OPTIONS.map((opt) => (
            <ToggleChip
              key={opt.label}
              active={filters.min_score === opt.value}
              onClick={() => selectScore(opt.value)}
            >
              {opt.label}
            </ToggleChip>
          ))}
        </div>
      </div>

      {/* Date range */}
      <div>
        <p className="text-xs font-medium text-muted-foreground/70 mb-2">Posted</p>
        <div className="flex gap-2">
          {[1, 7, 30].map((d) => (
            <ToggleChip key={d} active={filters.since_days === d} onClick={() => onChange({ ...filters, since_days: filters.since_days === d ? null : d })}>
              {d === 1 ? "24h" : d === 7 ? "7d" : "30d"}
            </ToggleChip>
          ))}
        </div>
      </div>

      {/* Sort */}
      <div>
        <p className="text-xs font-medium text-muted-foreground/70 mb-2">Sort by</p>
        <div className="flex gap-2">
          <ToggleChip active={filters.sort_by === "newest"} onClick={() => onChange({ ...filters, sort_by: "newest" })}>
            Newest
          </ToggleChip>
          <ToggleChip active={filters.sort_by === "score"} onClick={() => onChange({ ...filters, sort_by: "score" })}>
            Best match
          </ToggleChip>
        </div>
      </div>

      {/* Reset */}
      <Button variant="ghost" size="sm" className="w-full" onClick={reset}>
        <X className="h-3 w-3 mr-1" /> Reset filters
      </Button>
    </div>
  );
}
