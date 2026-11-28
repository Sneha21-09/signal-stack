"use client";
import { ExternalLink } from "lucide-react";
import * as React from "react";
import { useFetch } from "@/components/company-provider";
import { RequireCompany } from "@/components/require-company";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Empty, ErrorNote, PageHeader, ScoreBar, Spinner } from "@/components/ui/bits";
import { Input, Label, Select, Skeleton } from "@/components/ui/form";
import { api } from "@/lib/api";
import type { Company, Paged, Source } from "@/lib/types";
import { fmtDateTime, label } from "@/lib/utils";

const HEALTH: Record<string, "green" | "amber" | "red" | "neutral"> = { ok: "green", degraded: "amber", failed: "red", blocked: "red", unknown: "neutral" };

function Body({ company }: { company: Company }) {
  const [status, setStatus] = React.useState(""); const [category, setCategory] = React.useState("");
  const q = `/companies/${company.id}/sources?page_size=200${status ? `&status=${status}` : ""}${category ? `&category=${category}` : ""}`;
  const { data, error, loading, reload } = useFetch<Paged<Source>>(q, [company.bootstrap_status]);
  const [sel, setSel] = React.useState<number[]>([]); const [busy, setBusy] = React.useState<string>(""); const [err, setErr] = React.useState<unknown>(null);
  const [form, setForm] = React.useState({ name: "", url: "", category: "market", source_type: "page", why_it_matters: "" });
  const act = async (key: string, fn: () => Promise<unknown>) => { setBusy(key); setErr(null); try { await fn(); await reload(); } catch (e) { setErr(e); } setBusy(""); };
  const bulk = (s: string) => act("bulk", async () => { await api.post(`/companies/${company.id}/sources/bulk`, { ids: sel, status: s }); setSel([]); });
  const items = data?.items ?? [];
  return (
    <>
      <PageHeader title="Source manager" description="Only approved sources are crawled, and only where robots.txt allows. Each source states why it matters." actions={<>
        <Button variant="outline" disabled={!!busy} onClick={() => act("disc", () => api.post(`/companies/${company.id}/sources/discover`))}>{busy === "disc" && <Spinner />} Discover sources</Button>
        <Button disabled={!!busy} onClick={() => act("crawl", () => api.post(`/companies/${company.id}/crawl`))}>{busy === "crawl" && <Spinner />} Run crawl</Button></>} />
      <ErrorNote error={err ?? error} />
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <Select aria-label="Filter by status" className="w-40" value={status} onChange={(e) => setStatus(e.target.value)}><option value="">All statuses</option><option value="suggested">Suggested</option><option value="approved">Approved</option><option value="rejected">Rejected</option></Select>
        <Select aria-label="Filter by category" className="w-40" value={category} onChange={(e) => setCategory(e.target.value)}><option value="">All categories</option>{["customers", "competitors", "market", "internal"].map((c) => <option key={c} value={c}>{label(c)}</option>)}</Select>
        <span className="text-xs text-muted-foreground">{data?.total ?? 0} sources</span>
        {sel.length > 0 && <div className="ml-auto flex gap-2"><Button size="sm" onClick={() => bulk("approved")}>Approve {sel.length}</Button><Button size="sm" variant="outline" onClick={() => bulk("rejected")}>Reject {sel.length}</Button></div>}
      </div>
      {loading ? <Skeleton className="h-64" /> : !items.length ? <Empty title="No sources" hint="Run discovery to get suggestions based on the company website, competitors and industry." /> : (
        <div className="space-y-2">
          <label className="flex items-center gap-2 px-1 text-xs text-muted-foreground"><input type="checkbox" checked={sel.length === items.length} onChange={(e) => setSel(e.target.checked ? items.map((i) => i.id) : [])} /> Select all</label>
          {items.map((s) => (
            <Card key={s.id} className="animate-fade-up p-4"><div className="flex gap-3">
              <input type="checkbox" aria-label={`Select ${s.name}`} checked={sel.includes(s.id)} onChange={(e) => setSel(e.target.checked ? [...sel, s.id] : sel.filter((i) => i !== s.id))} className="mt-1" />
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-1.5"><span className="font-medium text-sm">{s.name}</span><Badge tone="outline">{label(s.category)}</Badge><Badge tone="outline">{label(s.source_type)}</Badge>
                  <Badge tone={s.status === "approved" ? "green" : s.status === "rejected" ? "red" : "neutral"}>{s.status}</Badge><Badge tone={HEALTH[s.health]}>{s.health}</Badge>{s.robots_allowed === false && <Badge tone="red">robots.txt disallows</Badge>}</div>
                <p className="mt-1 text-xs text-muted-foreground">{s.why_it_matters}</p>
                <a className="mt-1 flex items-center gap-1 truncate text-xs text-accent hover:underline" href={s.url} target="_blank" rel="noopener noreferrer"><ExternalLink className="h-3 w-3 shrink-0" />{s.url}</a>
                {s.health_detail && <p className="mt-1 text-xs text-red-700">{s.health_detail}</p>}
                <p className="mt-1 text-[11px] text-muted-foreground">Last checked {fmtDateTime(s.last_checked)} · origin {s.origin}</p>
              </div>
              <div className="flex shrink-0 flex-col items-end gap-2"><ScoreBar name="Reliability" value={s.reliability} />
                <div className="flex flex-wrap justify-end gap-1">
                  {s.status !== "approved" && <Button size="sm" variant="outline" onClick={() => act("a" + s.id, () => api.patch(`/sources/${s.id}`, { status: "approved" }))}>Approve</Button>}
                  {s.status !== "rejected" && <Button size="sm" variant="ghost" onClick={() => act("r" + s.id, () => api.patch(`/sources/${s.id}`, { status: "rejected" }))}>Reject</Button>}
                  <Button size="sm" variant="ghost" disabled={busy === "c" + s.id} onClick={() => act("c" + s.id, () => api.post(`/sources/${s.id}/check`))}>{busy === "c" + s.id ? <Spinner /> : "Check"}</Button>
                  <Button size="sm" variant="ghost" onClick={() => confirm("Remove this source?") && act("d" + s.id, () => api.del(`/sources/${s.id}`))}>Remove</Button>
                </div></div>
            </div></Card>))}
        </div>)}
      <Card className="mt-6"><CardContent className="pt-5">
        <h2 className="mb-3 text-sm font-semibold">Add a source manually</h2>
        <form className="grid gap-3 md:grid-cols-4" onSubmit={(e) => { e.preventDefault(); act("add", async () => { await api.post(`/companies/${company.id}/sources`, form); setForm({ ...form, name: "", url: "", why_it_matters: "" }); }); }}>
          <div><Label htmlFor="sn">Name</Label><Input id="sn" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></div>
          <div className="md:col-span-2"><Label htmlFor="su">URL (page or RSS/Atom feed)</Label><Input id="su" required value={form.url} onChange={(e) => setForm({ ...form, url: e.target.value })} /></div>
          <div><Label htmlFor="sc">Category</Label><Select id="sc" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>{["customers", "competitors", "market", "internal"].map((c) => <option key={c} value={c}>{label(c)}</option>)}</Select></div>
          <div><Label htmlFor="st">Type</Label><Select id="st" value={form.source_type} onChange={(e) => setForm({ ...form, source_type: e.target.value })}><option value="page">Web page (change detection)</option><option value="feed">RSS / Atom feed</option></Select></div>
          <div className="md:col-span-2"><Label htmlFor="sw">Why it matters</Label><Input id="sw" value={form.why_it_matters} onChange={(e) => setForm({ ...form, why_it_matters: e.target.value })} /></div>
          <div className="flex items-end"><Button type="submit" disabled={busy === "add"}>Add and approve</Button></div>
        </form></CardContent></Card>
    </>
  );
}
export function SourcesView() { return <RequireCompany>{(c) => <Body company={c} />}</RequireCompany>; }
