"use client";
import Link from "next/link";
import * as React from "react";
import { useFetch } from "@/components/company-provider";
import { RequireCompany } from "@/components/require-company";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Empty, ErrorNote, PageHeader, Spinner } from "@/components/ui/bits";
import { Skeleton, Textarea } from "@/components/ui/form";
import { api } from "@/lib/api";
import type { Company, Interview, Question } from "@/lib/types";

function Body({ company }: { company: Company }) {
  const { data, error, loading, setData, reload } = useFetch<Interview>(`/companies/${company.id}/interview`, [company.bootstrap_status]);
  const [text, setText] = React.useState(""); const [busy, setBusy] = React.useState(false); const [err, setErr] = React.useState<unknown>(null);
  const [editing, setEditing] = React.useState<number | null>(null);
  const run = async (fn: () => Promise<Interview>) => { setBusy(true); setErr(null); try { setData(await fn()); setText(""); setEditing(null); } catch (e) { setErr(e); } setBusy(false); };
  if (loading) return <Skeleton className="h-48" />;
  if (!data) return <Empty title="No interview yet" hint={error instanceof Error ? error.message : ""} action={<Button onClick={() => run(() => api.post<Interview>(`/companies/${company.id}/interview`))} disabled={busy}>{busy && <Spinner />} Generate interview</Button>} />;
  const current = data.questions.find((q) => q.id === data.current_question_id);
  const answered = data.questions.filter((q) => q.status !== "pending");
  const answer = (q: Question) => run(() => api.post<Interview>(`/questions/${q.id}/answer`, { text }));
  return (
    <div className="space-y-6">
      <ErrorNote error={err ?? error} />
      <div className="flex items-center gap-3 text-sm"><div className="h-2 flex-1 rounded-full bg-secondary"><div className="h-2 rounded-full bg-accent transition-all" style={{ width: `${(data.answered / Math.max(data.total, 1)) * 100}%` }} /></div><span className="tabular-nums text-muted-foreground">{data.answered}/{data.total} answered</span>
        <Badge tone="outline">v{data.version} · {data.generated_by}</Badge></div>
      {current ? (
        <Card className="animate-fade-up"><CardContent className="space-y-3 pt-5">
          <div className="flex gap-2"><Badge tone="blue">{current.topic}</Badge>{current.is_followup && <Badge tone="amber">Follow-up</Badge>}</div>
          <p className="text-lg font-medium leading-snug">{current.text}</p>
          {current.rationale && <p className="text-xs text-muted-foreground">Why we ask: {current.rationale}</p>}
          <Textarea aria-label="Your answer" autoFocus rows={4} value={text} onChange={(e) => setText(e.target.value)} placeholder="Answer in your own words…" />
          <div className="flex gap-2"><Button disabled={busy || !text.trim()} onClick={() => answer(current)}>{busy && <Spinner />} Submit answer</Button><Button variant="outline" disabled={busy} onClick={() => run(() => api.post<Interview>(`/questions/${current.id}/skip`))}>Skip</Button></div>
        </CardContent></Card>
      ) : <Card className="p-6 text-sm">Interview complete. Your answers now shape source discovery and relevance scoring. <Link className="text-accent underline" href="/dashboard/sources">Review sources</Link></Card>}
      {answered.length > 0 && <div className="space-y-2"><h2 className="text-sm font-semibold">Answered and skipped</h2>
        {answered.map((q) => (
          <Card key={q.id} className="p-4 text-sm">
            <p className="font-medium">{q.text} {q.is_followup && <Badge tone="amber">Follow-up</Badge>}</p>
            {editing === q.id ? (<div className="mt-2 space-y-2"><Textarea aria-label="Edit answer" value={text} onChange={(e) => setText(e.target.value)} /><div className="flex gap-2"><Button size="sm" disabled={busy || !text.trim()} onClick={() => answer(q)}>Save</Button><Button size="sm" variant="ghost" onClick={() => setEditing(null)}>Cancel</Button></div></div>)
              : (<div className="mt-1 flex items-start justify-between gap-3"><p className="text-muted-foreground">{q.status === "skipped" ? "Skipped" : q.answer?.text}</p>
                  {q.status === "skipped" ? <Button size="sm" variant="ghost" onClick={() => run(() => api.post<Interview>(`/questions/${q.id}/reopen`))}>Answer</Button> : <Button size="sm" variant="ghost" onClick={() => { setEditing(q.id); setText(q.answer?.text ?? ""); }}>Edit</Button>}</div>)}
          </Card>))}</div>}
      <div className="border-t pt-4"><Button variant="outline" size="sm" disabled={busy} onClick={() => confirm("Generate a new interview? The current one is archived and kept as history.") && run(() => api.post<Interview>(`/companies/${company.id}/interview`))}>Regenerate questions</Button>
        <Button variant="ghost" size="sm" onClick={reload}>Refresh</Button></div>
    </div>
  );
}
export function InterviewView() { return <RequireCompany>{(c) => <><PageHeader title="AI interview" description="One question at a time. Answers are remembered, follow-ups are added when useful, and nothing is asked twice." /><Body company={c} /></>}</RequireCompany>; }
