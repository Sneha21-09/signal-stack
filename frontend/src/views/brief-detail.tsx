"use client";
import Link from "next/link";
import { useFetch } from "@/components/company-provider";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ErrorNote, Notice, PageHeader } from "@/components/ui/bits";
import { Skeleton } from "@/components/ui/form";
import type { Brief, BriefItem, Narr } from "@/lib/types";
import { fmtDate } from "@/lib/utils";

const Items = ({ items }: { items: BriefItem[] }) => !items.length ? <p className="text-sm text-muted-foreground">Insufficient data: no qualifying signals in this period.</p> : (
  <ul className="space-y-3">{items.map((i) => (
    <li key={i.signal_id} className="text-sm"><p className="font-medium">{i.url.startsWith("http") ? <a className="hover:underline" href={i.url} target="_blank" rel="noopener noreferrer">{i.title}</a> : i.title} <sup className="text-muted-foreground">[S{i.signal_id}]</sup></p>
      <p className="text-xs"><span className="font-semibold">Fact:</span> {i.fact}</p>
      {i.interpretation && <p className="text-xs text-blue-900"><span className="font-semibold">Interpretation ({i.interpretation_by}):</span> {i.interpretation}</p>}</li>))}</ul>);
const Narrs = ({ items, none }: { items: Narr[]; none: string }) => !items.length ? <p className="text-sm text-muted-foreground">{none}</p> : <ul className="list-disc space-y-1 pl-4 text-sm">{items.map((i, k) => <li key={k}>{i.text} <sup className="text-muted-foreground">{i.signal_ids.map((n) => `[S${n}]`).join(" ")}</sup></li>)}</ul>;

export function BriefDetailView({ id }: { id: number }) {
  const { data: b, error, loading } = useFetch<Brief>(`/briefs/${id}`);
  if (loading) return <Skeleton className="h-96" />;
  if (!b) return <ErrorNote error={error} />;
  const c = b.content;
  const sec = (title: string, body: React.ReactNode) => <Card className="break-inside-avoid"><CardHeader><CardTitle>{title}</CardTitle></CardHeader><CardContent>{body}</CardContent></Card>;
  return (
    <div className="space-y-4">
      <PageHeader title={b.title} description={`${fmtDate(b.period_start)} to ${fmtDate(b.period_end)}`} actions={<>
        <Badge tone={c.narrative_by === "heuristic" ? "amber" : "blue"}>Narrative: {c.narrative_by}</Badge>
        <Button variant="outline" asChild><a href={`/api/briefs/${b.id}/markdown`} download={`brief-${b.id}.md`}>Download Markdown</a></Button>
        <Button variant="outline" onClick={() => window.print()}>Print / PDF</Button><Button variant="ghost" asChild><Link href="/dashboard/briefs">All briefs</Link></Button></>} />
      {c.data_notes.length > 0 && <Notice><p className="mb-1 font-semibold">Data sufficiency</p><ul className="list-disc pl-4">{c.data_notes.map((n) => <li key={n}>{n}</li>)}</ul></Notice>}
      {sec("Executive summary", <p className="text-sm">{c.summary}</p>)}
      <div className="grid gap-4 lg:grid-cols-2">
        {sec("Customer signals", <Items items={c.customer_signals} />)}{sec("Competitor intelligence", <Items items={c.competitor_intelligence} />)}
        {sec("Market intelligence", <Items items={c.market_intelligence} />)}{sec("Internal intelligence", <Items items={c.internal_intelligence} />)}
        {sec("Opportunities", <Narrs items={c.opportunities} none="None identified from the collected evidence." />)}{sec("Risks", <Narrs items={c.risks} none="None identified from the collected evidence." />)}
        {sec("Recommended actions", <Narrs items={c.recommended_actions} none="No actions recommended on the current evidence." />)}{sec("Watchlist", <Narrs items={c.watchlist} none="Nothing to watch yet." />)}
      </div>
      {sec("Source appendix", <ol className="space-y-1 text-xs">{c.source_appendix.map((a) => <li key={a.signal_id}>[S{a.signal_id}] {a.title}: {a.publisher}, {a.url.startsWith("http") ? <a className="text-accent underline" href={a.url} target="_blank" rel="noopener noreferrer">link</a> : "uploaded document"} · reliability {Math.round(a.source_reliability * 100)}%</li>)}</ol>)}
      <p className="text-xs text-muted-foreground">{c.disclaimer}</p>
    </div>
  );
}
