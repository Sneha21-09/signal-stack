"use client";
import * as React from "react";
import { useFetch } from "@/components/company-provider";
import { RequireCompany } from "@/components/require-company";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { ErrorNote, PageHeader, Spinner } from "@/components/ui/bits";
import { api } from "@/lib/api";
import type { Company, Job, Log, Paged } from "@/lib/types";
import { fmtDateTime, label } from "@/lib/utils";

const COPY: Record<string, string> = {
  weekly_brief: "Crawls every approved source, ranks new signals and generates the Monday Brief.",
  monthly_audit: "Re-checks every approved source (robots.txt, reachability, feed validity) and records source health.",
  crawl: "Collects new content on your monitoring frequency (daily or weekly) between briefs.",
};
function Body({ company }: { company: Company }) {
  const jobs = useFetch<Job[]>(`/companies/${company.id}/jobs`);
  const logs = useFetch<Paged<Log>>(`/companies/${company.id}/logs?page_size=20`);
  const [running, setRunning] = React.useState<number | null>(null); const [err, setErr] = React.useState<unknown>(null);
  const run = async (j: Job) => {
    setRunning(j.id); setErr(null);
    try {
      await api.post(`/jobs/${j.id}/run`);
      for (let i = 0; i < 90; i++) { await new Promise((r) => setTimeout(r, 3000)); await logs.reload(); const top = (await api.get<Paged<Log>>(`/companies/${company.id}/logs?page_size=1`)).items[0]; if (top && top.job_type === j.job_type && top.status !== "running") break; }
      await jobs.reload(); await logs.reload();
    } catch (e) { setErr(e); }
    setRunning(null);
  };
  return (
    <>
      <PageHeader title="Automation" description={`Schedules run in ${company.timezone}. Every run, scheduled or manual, is logged.`} />
      <ErrorNote error={err ?? jobs.error} />
      <div className="grid gap-4 md:grid-cols-3">{(jobs.data ?? []).map((j) => (
        <Card key={j.id}><CardHeader><CardTitle>{label(j.job_type)}</CardTitle><CardDescription>{COPY[j.job_type]}</CardDescription></CardHeader>
          <CardContent className="space-y-3 text-xs">
            <p>Schedule: <code className="rounded bg-secondary px-1">{j.cron}</code></p>
            <p>Next run: {j.enabled ? (j.next_run ? fmtDateTime(j.next_run) : "scheduler inactive") : "paused"}</p>
            <p>Last run: {fmtDateTime(j.last_run)} <Badge tone={j.last_status === "success" ? "green" : j.last_status === "error" ? "red" : "neutral"}>{j.last_status}</Badge></p>
            <div className="flex gap-2"><Button size="sm" disabled={running !== null} onClick={() => run(j)}>{running === j.id && <Spinner />} Run now</Button>
              <Button size="sm" variant="outline" onClick={async () => { await api.patch(`/jobs/${j.id}`, { enabled: !j.enabled }); jobs.reload(); }}>{j.enabled ? "Pause" : "Resume"}</Button></div>
          </CardContent></Card>))}</div>
      <Card className="mt-6"><CardHeader><CardTitle>Execution log</CardTitle></CardHeader><CardContent>
        {!logs.data?.items.length ? <p className="text-sm text-muted-foreground">No runs yet.</p> : (
          <div className="overflow-x-auto"><table className="w-full text-left text-xs"><thead className="text-muted-foreground"><tr><th className="py-2 pr-3">Started</th><th className="pr-3">Job</th><th className="pr-3">Trigger</th><th className="pr-3">Status</th><th>Result</th></tr></thead>
            <tbody className="divide-y">{logs.data.items.map((l) => <tr key={l.id}><td className="py-2 pr-3 whitespace-nowrap">{fmtDateTime(l.started_at)}</td><td className="pr-3">{label(l.job_type)}</td><td className="pr-3">{l.trigger}</td><td className="pr-3"><Badge tone={l.status === "success" ? "green" : l.status === "error" ? "red" : "blue"}>{l.status}</Badge></td><td>{l.message}</td></tr>)}</tbody></table></div>)}
      </CardContent></Card>
    </>
  );
}
export function AutomationView() { return <RequireCompany>{(c) => <Body company={c} />}</RequireCompany>; }
