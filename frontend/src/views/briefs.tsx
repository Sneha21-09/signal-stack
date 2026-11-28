"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import * as React from "react";
import { useFetch } from "@/components/company-provider";
import { RequireCompany } from "@/components/require-company";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Empty, ErrorNote, PageHeader, Spinner } from "@/components/ui/bits";
import { Select, Skeleton } from "@/components/ui/form";
import { api } from "@/lib/api";
import type { Action, Brief, Company, Paged } from "@/lib/types";
import { fmtDate, fmtDateTime } from "@/lib/utils";

function Body({ company }: { company: Company }) {
  const router = useRouter();
  const list = useFetch<Paged<Omit<Brief, "content" | "markdown">>>(`/companies/${company.id}/briefs?page_size=50`);
  const actions = useFetch<Action[]>(`/companies/${company.id}/actions?status=open`);
  const [busy, setBusy] = React.useState(false); const [days, setDays] = React.useState("7"); const [err, setErr] = React.useState<unknown>(null);
  const gen = async () => { setBusy(true); setErr(null); try { const b = await api.post<Brief>(`/companies/${company.id}/briefs/generate?days=${days}`); router.push(`/dashboard/briefs/${b.id}`); } catch (e) { setErr(e); setBusy(false); } };
  return (
    <>
      <PageHeader title="Monday brief" description="Executive reports built only from collected evidence. Thin sections say so rather than inventing content." actions={<>
        <Select aria-label="Period" className="w-36" value={days} onChange={(e) => setDays(e.target.value)}><option value="7">Last 7 days</option><option value="14">Last 14 days</option><option value="30">Last 30 days</option></Select>
        <Button onClick={gen} disabled={busy}>{busy && <Spinner />} Generate brief</Button></>} />
      <ErrorNote error={err ?? list.error} />
      <div className="grid gap-6 lg:grid-cols-[1fr_340px]">
        <div className="space-y-3">{list.loading ? <Skeleton className="h-32" /> : !list.data?.items.length ? <Empty title="No briefs yet" hint="Generate one now, or let the weekly automation produce it every Monday." /> :
          list.data.items.map((b) => (
            <Card key={b.id} className="animate-fade-up"><CardContent className="flex items-center justify-between gap-3 p-4">
              <div><Link href={`/dashboard/briefs/${b.id}`} className="font-medium hover:underline">{b.title}</Link><p className="text-xs text-muted-foreground">{fmtDate(b.period_start)} to {fmtDate(b.period_end)} · generated {fmtDateTime(b.created_at)}</p></div>
              <Badge tone={b.generated_by === "heuristic" ? "amber" : "blue"}>{b.generated_by}</Badge></CardContent></Card>))}</div>
        <Card className="h-fit"><CardHeader><CardTitle>Open actions</CardTitle></CardHeader><CardContent>
          {!actions.data?.length ? <p className="text-sm text-muted-foreground">No open actions.</p> : <ul className="space-y-3">{actions.data.map((a) => (
            <li key={a.id} className="text-sm"><div className="flex items-start justify-between gap-2"><span>{a.title}</span><Badge tone={a.priority === "high" ? "red" : "neutral"}>{a.priority}</Badge></div>
              <div className="mt-1 flex gap-2 text-xs"><button className="text-accent underline" onClick={async () => { await api.patch(`/actions/${a.id}`, { status: "done" }); actions.reload(); }}>Done</button><button className="text-muted-foreground underline" onClick={async () => { await api.patch(`/actions/${a.id}`, { status: "dismissed" }); actions.reload(); }}>Dismiss</button></div></li>))}</ul>}
        </CardContent></Card>
      </div>
    </>
  );
}
export function BriefsView() { return <RequireCompany>{(c) => <Body company={c} />}</RequireCompany>; }
