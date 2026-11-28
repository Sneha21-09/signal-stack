"use client";
import { useSearchParams } from "next/navigation";
import * as React from "react";
import { useFetch } from "@/components/company-provider";
import { RequireCompany } from "@/components/require-company";
import { SignalCard } from "@/components/signal-card";
import { Button } from "@/components/ui/button";
import { Empty, ErrorNote, PageHeader } from "@/components/ui/bits";
import { Input, Select, Skeleton } from "@/components/ui/form";
import type { Company, Paged, Signal } from "@/lib/types";
import { label } from "@/lib/utils";

const CLASSES = ["product_launch", "pricing", "funding", "partnership", "regulation", "customer_complaint", "customer_praise", "market_trend", "technology", "legal_risk", "outage_security", "expansion", "leadership", "hiring", "internal_metric", "internal_risk", "other"];

function Body({ company }: { company: Company }) {
  const params = useSearchParams();
  const [f, setF] = React.useState({ category: params.get("category") ?? "", classification: "", q: "", min_score: "0", sort: "rank", page: 1 });
  const [qDebounced, setQ] = React.useState("");
  React.useEffect(() => { const t = setTimeout(() => setQ(f.q), 300); return () => clearTimeout(t); }, [f.q]);
  const qs = new URLSearchParams({ page: String(f.page), page_size: "15", sort: f.sort, min_score: f.min_score });
  if (f.category) qs.set("category", f.category); if (f.classification) qs.set("classification", f.classification); if (qDebounced) qs.set("q", qDebounced);
  const { data, error, loading, reload } = useFetch<Paged<Signal>>(`/companies/${company.id}/signals?${qs}`);
  const set = (k: string, v: string) => setF({ ...f, [k]: v, page: 1 });
  const pages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1;
  return (
    <>
      <PageHeader title="Intelligence feed" description="Every item shows the verified fact, the interpretation (kept separate), its evidence and its scores." />
      <div className="mb-4 flex flex-wrap gap-2">
        <Input aria-label="Search signals" className="w-56" placeholder="Search…" value={f.q} onChange={(e) => setF({ ...f, q: e.target.value, page: 1 })} />
        <Select aria-label="Category" className="w-36" value={f.category} onChange={(e) => set("category", e.target.value)}><option value="">All categories</option>{["customers", "competitors", "market", "internal"].map((c) => <option key={c} value={c}>{label(c)}</option>)}</Select>
        <Select aria-label="Classification" className="w-44" value={f.classification} onChange={(e) => set("classification", e.target.value)}><option value="">All types</option>{CLASSES.map((c) => <option key={c} value={c}>{label(c)}</option>)}</Select>
        <Select aria-label="Minimum score" className="w-36" value={f.min_score} onChange={(e) => set("min_score", e.target.value)}><option value="0">Any score</option><option value="0.3">Rank ≥ 30%</option><option value="0.5">Rank ≥ 50%</option><option value="0.65">Rank ≥ 65%</option></Select>
        <Select aria-label="Sort" className="w-36" value={f.sort} onChange={(e) => set("sort", e.target.value)}><option value="rank">Highest rank</option><option value="recent">Most recent</option></Select>
      </div>
      <ErrorNote error={error} />
      {loading ? <div className="space-y-3">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-32" />)}</div> : !data?.items.length ? <Empty title="No signals match" hint="Approve sources and run a crawl, or loosen the filters. Nothing is shown unless real content was collected." /> : (
        <div className="space-y-3">{data.items.map((s) => <SignalCard key={s.id} signal={s} onChange={reload} />)}
          <div className="flex items-center justify-between pt-2 text-sm"><span className="text-muted-foreground">{data.total} signals · page {data.page} of {pages}</span>
            <div className="flex gap-2"><Button variant="outline" size="sm" disabled={f.page <= 1} onClick={() => setF({ ...f, page: f.page - 1 })}>Previous</Button><Button variant="outline" size="sm" disabled={f.page >= pages} onClick={() => setF({ ...f, page: f.page + 1 })}>Next</Button></div></div></div>)}
    </>
  );
}
export function FeedView() { return <React.Suspense fallback={<Skeleton className="h-64" />}><RequireCompany>{(c) => <Body company={c} />}</RequireCompany></React.Suspense>; }
