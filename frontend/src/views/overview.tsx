"use client";
import Link from "next/link";
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useFetch } from "@/components/company-provider";
import { RequireCompany } from "@/components/require-company";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ClassBadge, Empty, ErrorNote, PageHeader } from "@/components/ui/bits";
import { Skeleton } from "@/components/ui/form";
import type { Company, Overview, Signal } from "@/lib/types";
import { fmtDateTime, label, pct } from "@/lib/utils";

function List({ items, empty }: { items: Signal[]; empty: string }) {
  if (!items.length) return <p className="text-sm text-muted-foreground">{empty}</p>;
  return <ul className="space-y-3">{items.map((s) => (
    <li key={s.id} className="text-sm"><div className="mb-1 flex gap-1.5"><Badge tone="outline">{label(s.category)}</Badge><ClassBadge value={s.classification} /></div>
      <Link href="/dashboard/feed" className="font-medium leading-snug hover:underline">{s.title}</Link><p className="text-xs text-muted-foreground">{s.publisher} · rank {pct(s.rank_score)}</p></li>))}</ul>;
}

function Body({ company }: { company: Company }) {
  const { data, error, loading } = useFetch<Overview>(`/companies/${company.id}/overview`, [company.bootstrap_status]);
  if (loading) return <div className="grid gap-4 md:grid-cols-4">{[0, 1, 2, 3].map((i) => <Skeleton key={i} className="h-24" />)}</div>;
  if (!data) return <ErrorNote error={error} />;
  const k = data.kpis;
  const kpis = [["Signals this week", k.signals_7d], ["Total signals", k.signals_total], ["Approved sources", k.sources_approved], ["Competitors tracked", k.competitors],
    ["Avg source reliability", pct(k.avg_source_reliability)], ["Avg evidence strength", pct(k.avg_evidence_strength)], ["Unhealthy sources", k.sources_unhealthy], ["Last crawl", fmtDateTime(k.last_crawl)]];
  return (
    <div className="space-y-6">
      {k.signals_total === 0 && <Empty title="No intelligence collected yet" hint={k.sources_approved ? "Run a crawl from the Signal Stack page." : "Approve sources in the Source Manager, then run a crawl. Nothing is shown until real content is collected."} action={<Link className="text-sm text-accent underline" href="/dashboard/sources">Open Source Manager</Link>} />}
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">{kpis.map(([n, v]) => <Card key={n as string} className="animate-fade-up p-4"><p className="text-xs text-muted-foreground">{n}</p><p className="mt-1 text-2xl font-semibold tabular-nums">{v}</p></Card>)}</div>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card><CardHeader><CardTitle>Signals by category</CardTitle></CardHeader><CardContent className="h-56"><ResponsiveContainer width="100%" height="100%"><BarChart data={data.by_category}><CartesianGrid vertical={false} stroke="#E5E9F0" /><XAxis dataKey="category" tickLine={false} fontSize={12} /><YAxis allowDecimals={false} width={28} tickLine={false} fontSize={12} /><Tooltip /><Bar dataKey="signals" fill="#1F5FBF" radius={[4, 4, 0, 0]} /></BarChart></ResponsiveContainer></CardContent></Card>
        <Card><CardHeader><CardTitle>New signals per week</CardTitle></CardHeader><CardContent className="h-56"><ResponsiveContainer width="100%" height="100%"><LineChart data={data.trend}><CartesianGrid vertical={false} stroke="#E5E9F0" /><XAxis dataKey="week" tickLine={false} fontSize={12} /><YAxis allowDecimals={false} width={28} tickLine={false} fontSize={12} /><Tooltip /><Line dataKey="signals" stroke="#0F2547" strokeWidth={2} dot={{ r: 3 }} /></LineChart></ResponsiveContainer></CardContent></Card>
      </div>
      <Card><CardHeader><CardTitle>Important developments</CardTitle></CardHeader><CardContent><List items={data.important} empty="No developments in the last 14 days." /></CardContent></Card>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card><CardHeader><CardTitle>Opportunities</CardTitle></CardHeader><CardContent><List items={data.opportunities} empty="No opportunity-type signals identified yet." /></CardContent></Card>
        <Card><CardHeader><CardTitle>Risks</CardTitle></CardHeader><CardContent><List items={data.risks} empty="No risk-type signals identified yet." /></CardContent></Card>
      </div>
      <Card><CardHeader><CardTitle>Recent activity</CardTitle></CardHeader><CardContent>
        {data.activity.length ? <ul className="divide-y text-sm">{data.activity.map((a, i) => <li key={i} className="flex flex-wrap justify-between gap-2 py-2"><span><span className="font-medium">{a.label}</span> <span className="text-muted-foreground">{a.detail}</span></span><span className="text-xs text-muted-foreground">{fmtDateTime(a.when)}</span></li>)}</ul> : <p className="text-sm text-muted-foreground">No activity yet.</p>}
      </CardContent></Card>
    </div>
  );
}

export function OverviewView() {
  return <RequireCompany>{(c) => <><PageHeader title={`${c.name} intelligence overview`} description="Live KPIs computed from collected, deduplicated and ranked signals." /><Body company={c} /></>}</RequireCompany>;
}
