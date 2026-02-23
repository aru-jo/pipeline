/**
 * API client — thin wrappers around fetch for each backend route.
 */

const API_BASE = process.env.NEXT_PUBLIC_API_URL
  ? `${process.env.NEXT_PUBLIC_API_URL}/api/v1`
  : "/api/v1";

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...options?.headers },
    ...options,
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(`API error ${res.status}: ${err}`);
  }
  return res.json() as Promise<T>;
}

// ── Jobs ──────────────────────────────────────────────────────────────────────

export function buildJobsUrl(params: Record<string, string | string[] | boolean | number | undefined>) {
  const sp = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === null) continue;
    if (Array.isArray(value)) {
      value.forEach((v) => sp.append(key, String(v)));
    } else {
      sp.append(key, String(value));
    }
  }
  return `${API_BASE}/jobs?${sp.toString()}`;
}

export async function fetchJobs(params: Record<string, unknown>) {
  const url = buildJobsUrl(params as Record<string, string | string[] | boolean | number | undefined>);
  const res = await fetch(url);
  if (!res.ok) throw new Error(`API error ${res.status}`);
  return res.json();
}

export async function fetchJob(id: number) {
  return apiFetch(`/jobs/${id}`);
}

// ── Companies ─────────────────────────────────────────────────────────────────

export async function fetchCompanies(params?: Record<string, unknown>) {
  const sp = new URLSearchParams();
  if (params) {
    for (const [k, v] of Object.entries(params)) {
      if (v !== undefined) sp.append(k, String(v));
    }
  }
  return apiFetch<unknown[]>(`/companies?${sp.toString()}`);
}

// ── Applications ─────────────────────────────────────────────────────────────

export async function fetchApplications() {
  return apiFetch<unknown[]>("/applications");
}

export async function createApplication(jobId: number, status = "saved") {
  return apiFetch("/applications", {
    method: "POST",
    body: JSON.stringify({ job_id: jobId, status }),
  });
}

export async function updateApplication(
  appId: number,
  payload: { status?: string; notes?: string; applied_at?: string }
) {
  return apiFetch(`/applications/${appId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function deleteApplication(appId: number) {
  const res = await fetch(`${API_BASE}/applications/${appId}`, { method: "DELETE" });
  if (!res.ok) throw new Error(`API error ${res.status}`);
}

// ── Sources ───────────────────────────────────────────────────────────────────

export async function fetchSources() {
  return apiFetch<unknown[]>("/sources");
}

export async function updateSource(id: number, payload: { is_enabled?: boolean; scrape_interval_minutes?: number }) {
  return apiFetch(`/sources/${id}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function triggerScrape(sourceId: number) {
  return apiFetch(`/sources/${sourceId}/run`, { method: "POST" });
}

export async function fetchStats() {
  return apiFetch<{ total_jobs: number; active_jobs: number; jobs_added_today: number; total_companies: number }>(
    "/sources/stats/summary"
  );
}
