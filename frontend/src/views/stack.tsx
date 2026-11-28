"use client";
import Link from "next/link";
import * as React from "react";
import { useFetch } from "@/components/company-provider";
import { RequireCompany } from "@/components/require-company";
import { SignalCard } from "@/components/signal-card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { ErrorNote, Notice, PageHeader, Spinner } from "@/components/ui/bits";
import { Skeleton } from "@/components/ui/form";
import { api } from "@/lib/api";
import type { Company, Doc, StackEntry } from "@/lib/types";
import { fmtDate, label } from "@/lib/utils";

function Internal({ company, onDone }: { company: Company; onDone: () => void }) {
  const docs = useFetch<Doc[]>(`/companies/${company.id}/documents`);
  const [busy, setBusy] = React.useState(false); const [err, setErr] = React.useState<unknown>(null);
  const upload = async (file?: File) => { if (!file) return; setBusy(true); setErr(null); try { await api.upload(`/companies/${company.id}/documents`, file); await docs.reload(); onDone(); } catch (e) { setErr(e); } setBusy(false); };
  return (
    <div className="mt-3 space-y-2 border-t pt-3">
      <ErrorNote error={err} />
      <label className="flex cursor-pointer items-center justify-between rounded-md border border-dashed p-3 text-sm hover:bg-secondary/60">
        <span>{busy ? <><Spinner className="mr-2 inline" />Analysing…</> : "Upload CSV, Excel, PDF or TXT (max 10 MB)"}</span>
        <input type="file" className="sr-only" accept=".csv,.xlsx,.pdf,.txt" disabled={busy} onChange={(e) => { upload(e.target.files?.[0]); e.target.value = ""; }} />
        <span className="rounded-md border bg-card px-3 py-1 text-xs font-medium">Choose file</span>
      </label>
      <ul className="space-y-1 text-xs">{(docs.data ?? []).map((d) => (
        <li key={d.id} className="flex items-center justify-between"><span>{d.filename} <span className="text-muted-foreground">· {fmtDate(d.uploaded_at)} · {d.summary.signals_created ?? 0} signals</span></span>
          <button className="text-muted-foreground underline" onClick={async () => { await api.del(`/documents/${d.id}`); await docs.reload(); onDone(); }}>Remove</button></li>))}</ul>
    </div>
  );
}

function Body({ company }: { company: Company }) {
  const { data, error, loading, reload } = useFetch<StackEntry[]>(`/companies/${company.id}/stack`);
  const [busy, setBusy] = React.useState(false); const [msg, setMsg] = React.useState(""); const [err, setErr] = React.useState<unknown>(null);
  const crawl = async () => { setBusy(true); setErr(null); setMsg(""); try { await api.post(`/companies/${company.id}/crawl`); setMsg("Crawl started. Results appear as sources are processed; refresh in a minute."); setTimeout(reload, 15000); } catch (e) { setErr(e); } setBusy(false); };
  return (
    <>
      <PageHeader title="Signal Stack" description="Four intelligence categories, generated from your company context, interview answers and approved sources." actions={<><Button variant="outline" onClick={reload}>Refresh</Button><Button onClick={crawl} disabled={busy}>{busy && <Spinner />} Run crawl now</Button></>} />
      <ErrorNote error={err ?? error} />
      {msg && <Notice tone="blue">{msg}</Notice>}
      {loading ? <div className="grid gap-4 md:grid-cols-2"><Skeleton className="h-64" /><Skeleton className="h-64" /></div> : (
        <div className="grid gap-4 lg:grid-cols-2">{(data ?? []).map((s) => (
          <Card key={s.category} className="animate-fade-up">
            <CardHeader><div className="flex items-center justify-between"><CardTitle>{label(s.category)}</CardTitle><Badge tone={s.sufficient ? "green" : "amber"}>{s.signal_count} signals</Badge></div><CardDescription>{s.description}</CardDescription></CardHeader>
            <CardContent className="space-y-3 text-sm">
              <div className="flex flex-wrap gap-1.5 text-xs">
                <Badge tone="outline">{s.sources_approved} approved sources</Badge>{s.sources_suggested > 0 && <Badge tone="amber">{s.sources_suggested} awaiting approval</Badge>}
                {s.category === "customers" && <><Badge tone="outline">Avg sentiment {s.avg_sentiment ?? "n/a"}</Badge><Badge tone="red">{s.complaints ?? 0} complaints</Badge></>}
                {s.category === "competitors" && <Badge tone="outline">{s.competitors_tracked ?? 0} competitors tracked</Badge>}
                {Object.entries(s.classifications).map(([k, v]) => <Badge key={k}>{label(k)} · {v}</Badge>)}
              </div>
              {s.note && <Notice>{s.note}</Notice>}
              {s.top_signals.map((sig) => <SignalCard key={sig.id} signal={sig} />)}
              {s.monitoring.length > 0 && <p className="text-xs text-muted-foreground">Monitoring: {s.monitoring.join(" · ")}</p>}
              {s.category === "internal" && <Internal company={company} onDone={reload} />}
              <Link href={`/dashboard/feed?category=${s.category}`} className="text-xs text-accent underline">Open in feed</Link>
            </CardContent>
          </Card>))}</div>)}
    </>
  );
}
export function StackView() { return <RequireCompany>{(c) => <Body company={c} />}</RequireCompany>; }
