export interface Company {
  id: number;
  name: string;
  slug: string;
  domain: string | null;
  logo_url: string | null;
  size_range: string | null;
  industry: string | null;
  open_jobs_count: number;
  created_at: string;
  updated_at: string;
}

export interface Job {
  id: number;
  company_id: number;
  source_id: number;
  company: Company;
  source_name: string;
  title: string;
  url: string;
  apply_url: string | null;
  location_raw: string | null;
  remote_ok: boolean;
  matches_keywords: boolean;
  matches_location: boolean;
  relevance_score: number | null;
  salary_min: number | null;
  salary_max: number | null;
  salary_currency: string | null;
  is_active: boolean;
  first_seen_at: string;
  last_seen_at: string;
  application_status: string | null;
  description_html?: string | null;
  description_text?: string | null;
}

export interface JobListResponse {
  items: Job[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface Application {
  id: number;
  job_id: number;
  job_title: string;
  company_name: string;
  status: ApplicationStatus;
  applied_at: string | null;
  notes: string | null;
  resume_version: string | null;
  created_at: string;
  updated_at: string;
  events: ApplicationEvent[];
}

export interface ApplicationEvent {
  id: number;
  from_status: string | null;
  to_status: string;
  note: string | null;
  created_at: string;
}

export type ApplicationStatus =
  | "saved"
  | "applied"
  | "interviewing"
  | "offer"
  | "rejected"
  | "withdrawn"
  | "ignored";

export interface Source {
  id: number;
  name: string;
  source_type: string;
  is_enabled: boolean;
  scrape_interval_minutes: number;
  last_run_at: string | null;
  last_run_status: "ok" | "error" | "running" | "never";
  last_run_jobs_found: number;
  last_error_message: string | null;
  consecutive_failures: number;
  created_at: string;
}

export interface SSEEvent {
  type: "new_job" | "scrape_complete" | "connected";
  job_id?: number;
  title?: string;
  company?: string;
  location?: string | null;
  source?: string;
  jobs_found?: number;
  ts: string;
}
