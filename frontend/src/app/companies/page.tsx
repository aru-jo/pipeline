"use client";

import { useEffect, useState } from "react";
import { Search } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import Link from "next/link";
import { fetchCompanies } from "@/lib/api";
import type { Company } from "@/types";

export default function CompaniesPage() {
  const [companies, setCompanies] = useState<Company[]>([]);
  const [loading, setLoading] = useState(true);
  const [q, setQ] = useState("");

  useEffect(() => {
    setLoading(true);
    const params: Record<string, unknown> = { page_size: 200 };
    if (q) params.q = q;

    fetchCompanies(params)
      .then((data) => setCompanies(data as Company[]))
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [q]);

  return (
    <div className="max-w-6xl mx-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-bold">Companies</h1>
        <p className="text-muted-foreground text-sm">{companies.length} companies tracked</p>
      </div>

      {/* Filters */}
      <div className="bg-card/40 backdrop-blur-sm border border-white/5 rounded-xl p-4 mb-4">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search companies..."
            className="pl-9"
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
        </div>
      </div>

      {/* Table */}
      <div className="bg-card/60 backdrop-blur-sm border border-white/5 rounded-xl overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-white/3">
            <tr>
              <th className="text-left px-4 py-3 font-medium text-muted-foreground/70">Company</th>
              <th className="text-right px-4 py-3 font-medium text-muted-foreground/70">Relevant Roles</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td colSpan={2} className="text-center py-12 text-muted-foreground">
                  Loading...
                </td>
              </tr>
            ) : companies.length === 0 ? (
              <tr>
                <td colSpan={2} className="text-center py-12 text-muted-foreground">
                  No companies found
                </td>
              </tr>
            ) : (
              companies.map((company) => (
                <tr key={company.id} className="border-t border-white/5 hover:bg-white/4 transition-colors">
                  <td className="px-4 py-3">
                    <div className="font-medium">{company.name}</div>
                  </td>
                  <td className="px-4 py-3 text-right">
                    {company.open_jobs_count > 0 ? (
                      <Link href={`/dashboard?q=${encodeURIComponent(company.name)}`}>
                        <Badge variant="secondary" className="cursor-pointer bg-primary/10 text-primary border border-primary/20 hover:bg-primary/20 transition-colors">
                          {company.open_jobs_count}
                        </Badge>
                      </Link>
                    ) : (
                      <span className="text-muted-foreground">0</span>
                    )}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
