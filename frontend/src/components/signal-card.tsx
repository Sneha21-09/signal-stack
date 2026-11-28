"use client";
import { ChevronDown, ExternalLink } from "lucide-react";
import * as React from "react";
import { api } from "@/lib/api";
import type { Signal } from "@/lib/types";
import { fmtDate, label } from "@/lib/utils";
import { Badge } from "./ui/badge";
import { Button } from "./ui/button";
import { Card } from "./ui/card";
import { ClassBadge, ScoreBar } from "./ui/bits";

export function SignalCard({ signal, onChange }: { signal: Signal; onChange?: () => void }) {
  const [open, setOpen] = React.useState(false);
  const [detail, setDetail] = React.useState<Signal | null>(null);
  const toggle = async () => {
    setOpen(!open);
    if (!detail) setDetail(await api.get<Signal>(`/signals/${signal.id}`));
  };
  const set = async (status: string) => { await api.patch(`/signals/${signal.id}`, { status }); onChange?.(); };
  const link = signal.url.startsWith("http") ? signal.url : null;
  return (
    <Card className="animate-fade-up p-4">
      <div className="flex flex-wrap items-center gap-1.5">
        <Badge tone="outline">{label(signal.category)}</Badge>
        <ClassBadge value={signal.classification} />
        {signal.cluster_count > 1 && <Badge tone="green">{signal.cluster_count} corroborating sources</Badge>}
        {signal.status === "new" && <Badge tone="blue">New</Badge>}
        <span className="ml-auto text-xs text-muted-foreground">{signal.publisher} · {fmtDate(signal.published_at ?? signal.first_seen)}</span>
      </div>
      <h3 className="mt-2 text-sm font-semibold leading-snug">
        {link ? <a href={link} target="_blank" rel="noopener noreferrer" className="hover:underline">{signal.title} <ExternalLink className="inline h-3 w-3 align-baseline text-muted-foreground" /></a> : signal.title}
      </h3>
      <div className="mt-2 grid gap-2 text-xs md:grid-cols-2">
        <p className="rounded-md bg-secondary/60 p-2"><span className="font-semibold">Verified from source: </span>{signal.fact}</p>
        {signal.interpretation && <p className="rounded-md border border-blue-100 bg-blue-50/60 p-2"><span className="font-semibold">Interpretation ({signal.interpretation_by || "heuristic"}): </span>{signal.interpretation}</p>}
      </div>
      <div className="mt-3 flex flex-wrap items-end gap-4">
        <ScoreBar name="Rank" value={signal.rank_score} />
        <ScoreBar name="Source reliability" value={signal.source_reliability} />
        <ScoreBar name="Evidence strength" value={signal.evidence_strength} />
        <ScoreBar name="Strategic relevance" value={signal.strategic_relevance} />
        <ScoreBar name="Impact" value={signal.impact} />
        <ScoreBar name="Urgency" value={signal.urgency} />
        <div className="ml-auto flex gap-1">
          <Button variant="ghost" size="sm" onClick={toggle} aria-expanded={open}>Evidence <ChevronDown className={`h-3 w-3 transition-transform ${open ? "rotate-180" : ""}`} /></Button>
          {onChange && signal.status !== "dismissed" && <Button variant="ghost" size="sm" onClick={() => set("dismissed")}>Dismiss</Button>}
          {onChange && signal.status === "new" && <Button variant="ghost" size="sm" onClick={() => set("read")}>Mark read</Button>}
        </div>
      </div>
      {open && (
        <ul className="mt-3 space-y-2 border-t pt-3 text-xs">
          {(detail?.evidence ?? []).map((e) => (
            <li key={e.id} className="rounded-md border p-2">
              <p>“{e.snippet}”</p>
              <p className="mt-1 text-muted-foreground">{e.kind === "document" ? "Uploaded document" : e.publisher} · {fmtDate(e.published_at)} {e.url.startsWith("http") && <> · <a className="underline" href={e.url} target="_blank" rel="noopener noreferrer">source</a></>}</p>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
