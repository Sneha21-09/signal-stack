"use client";
import * as React from "react";
import { useFetch, useCompany } from "@/components/company-provider";
import { RequireCompany } from "@/components/require-company";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Empty, ErrorNote, Notice, PageHeader, Spinner } from "@/components/ui/bits";
import { Input, Label, Skeleton, Textarea } from "@/components/ui/form";
import { api } from "@/lib/api";
import type { Company, Competitor, Profile } from "@/lib/types";
import { fmtDate } from "@/lib/utils";

const lines = (s: string) => s.split("\n").map((x) => x.trim()).filter(Boolean);

function Competitors({ company }: { company: Company }) {
  const { data, reload, error } = useFetch<Competitor[]>(`/companies/${company.id}/competitors`, [company.bootstrap_status]);
  const [busy, setBusy] = React.useState(false);
  const [name, setName] = React.useState(""); const [url, setUrl] = React.useState(""); const [err, setErr] = React.useState<unknown>(null);
  const act = async (fn: () => Promise<unknown>) => { setBusy(true); setErr(null); try { await fn(); await reload(); } catch (e) { setErr(e); } setBusy(false); };
  const approved = (data ?? []).filter((c) => c.status === "approved").length;
  return (
    <Card>
      <CardHeader className="flex-row items-center justify-between"><CardTitle>Competitors ({approved} approved)</CardTitle>
        <Button size="sm" variant="outline" disabled={busy} onClick={() => act(() => api.post(`/companies/${company.id}/competitors/discover`))}>{busy && <Spinner />} Discover competitors</Button></CardHeader>
      <CardContent className="space-y-3">
        <ErrorNote error={error ?? err} />
        {!data?.length ? <p className="text-sm text-muted-foreground">No competitors yet. Without an AI provider, names come only from your interview answers or manual entry; they are never guessed.</p> : (
          <ul className="divide-y">{data.map((c) => (
            <li key={c.id} className="flex flex-wrap items-center justify-between gap-2 py-2 text-sm">
              <div><span className="font-medium">{c.name}</span> <Badge tone={c.status === "approved" ? "green" : c.status === "rejected" ? "red" : "neutral"}>{c.status}</Badge> {c.origin === "ai" && <Badge tone="amber">AI-suggested</Badge>} {c.url_verified && <Badge tone="blue">URL verified</Badge>}
                <p className="text-xs text-muted-foreground">{c.rationale} {c.url && <a href={c.url} className="underline" target="_blank" rel="noopener noreferrer">{c.url}</a>}</p></div>
              <div className="flex gap-1">
                {c.status !== "approved" && <Button size="sm" variant="outline" onClick={() => act(() => api.patch(`/competitors/${c.id}`, { status: "approved" }))}>Approve</Button>}
                {c.status !== "rejected" && <Button size="sm" variant="ghost" onClick={() => act(() => api.patch(`/competitors/${c.id}`, { status: "rejected" }))}>Reject</Button>}
                <Button size="sm" variant="ghost" onClick={() => act(() => api.del(`/competitors/${c.id}`))}>Remove</Button>
              </div>
            </li>))}</ul>)}
        <form className="flex flex-wrap gap-2 border-t pt-3" onSubmit={(e) => { e.preventDefault(); act(async () => { await api.post(`/companies/${company.id}/competitors`, { name, url }); setName(""); setUrl(""); }); }}>
          <Input aria-label="Competitor name" required className="w-56" placeholder="Competitor name" value={name} onChange={(e) => setName(e.target.value)} />
          <Input aria-label="Competitor URL" className="w-64" placeholder="https://competitor.com (optional)" value={url} onChange={(e) => setUrl(e.target.value)} />
          <Button type="submit" size="sm" disabled={busy}>Add competitor</Button>
        </form>
      </CardContent>
    </Card>
  );
}

function Body({ company }: { company: Company }) {
  const { refresh } = useCompany();
  const { data, error, loading, reload } = useFetch<Profile>(`/companies/${company.id}/profile`, [company.bootstrap_status]);
  const [edit, setEdit] = React.useState(false); const [busy, setBusy] = React.useState(false); const [err, setErr] = React.useState<unknown>(null);
  const [f, setF] = React.useState({ summary: "", positioning: "", products: "", customers: "", keywords: "", notes: "" });
  React.useEffect(() => { if (data) setF({ summary: data.summary, positioning: data.positioning, products: data.products.join("\n"), customers: data.customers.join("\n"), keywords: data.keywords.join(", "), notes: data.notes }); }, [data]);
  const save = async () => { setBusy(true); try { await api.patch(`/companies/${company.id}/profile`, { summary: f.summary, positioning: f.positioning, products: lines(f.products), customers: lines(f.customers), keywords: f.keywords.split(",").map((k) => k.trim()).filter(Boolean), notes: f.notes }); setEdit(false); await reload(); } catch (e) { setErr(e); } setBusy(false); };
  const research = async () => { setBusy(true); setErr(null); try { await api.post(`/companies/${company.id}/research`); await reload(); await refresh(); } catch (e) { setErr(e); } setBusy(false); };
  return (
    <div className="space-y-6">
      <ErrorNote error={err} />
      {company.bootstrap_status === "running" && <Notice tone="blue">Researching {company.name}: {company.bootstrap_message}…</Notice>}
      {company.bootstrap_status !== "running" && company.bootstrap_message && <Notice>{company.bootstrap_message}</Notice>}
      {loading ? <Skeleton className="h-48" /> : !data ? (Boolean(error) && <Empty title="No profile yet" hint="Run research to read the public website, or write the profile by hand." action={<Button onClick={research} disabled={busy}>{busy && <Spinner />} Research website</Button>} />) : (
        <Card>
          <CardHeader className="flex-row items-center justify-between"><CardTitle>Profile <Badge className="ml-2" tone={data.generated_by.startsWith("heuristic") ? "amber" : "blue"}>{data.generated_by || "manual"}</Badge></CardTitle>
            <div className="flex gap-2"><Button size="sm" variant="outline" onClick={research} disabled={busy}>{busy && <Spinner />} Re-research</Button><Button size="sm" onClick={() => (edit ? save() : setEdit(true))} disabled={busy}>{edit ? "Save" : "Edit"}</Button>{edit && <Button size="sm" variant="ghost" onClick={() => setEdit(false)}>Cancel</Button>}</div></CardHeader>
          <CardContent className="grid gap-4 md:grid-cols-2">
            {([["summary", "What the company does"], ["positioning", "Positioning"]] as const).map(([k, l]) => <div key={k}><Label>{l}</Label>{edit ? <Textarea value={f[k]} onChange={(e) => setF({ ...f, [k]: e.target.value })} /> : <p className="text-sm">{data[k] || "Not available."}</p>}</div>)}
            {([["products", "Products and services"], ["customers", "Customers (one per line)"]] as const).map(([k, l]) => <div key={k}><Label>{l}</Label>{edit ? <Textarea value={f[k]} onChange={(e) => setF({ ...f, [k]: e.target.value })} /> : data[k].length ? <ul className="list-disc pl-4 text-sm">{data[k].map((x) => <li key={x}>{x}</li>)}</ul> : <p className="text-sm text-muted-foreground">Not identified. Add manually or answer the interview.</p>}</div>)}
            <div><Label>Monitoring keywords</Label>{edit ? <Input value={f.keywords} onChange={(e) => setF({ ...f, keywords: e.target.value })} /> : <div className="flex flex-wrap gap-1">{data.keywords.map((k) => <Badge key={k}>{k}</Badge>)}</div>}</div>
            <div><Label>Your notes</Label>{edit ? <Textarea value={f.notes} onChange={(e) => setF({ ...f, notes: e.target.value })} /> : <p className="whitespace-pre-wrap text-sm">{data.notes || "None."}</p>}</div>
            <div className="md:col-span-2"><Label>Verified facts (read from the company’s own pages · {fmtDate(data.researched_at)})</Label>
              <ul className="space-y-1 text-sm">{data.facts.map((x, i) => <li key={i}>{x.text} <a className="text-xs text-accent underline" href={x.url} target="_blank" rel="noopener noreferrer">source</a></li>)}</ul></div>
          </CardContent>
        </Card>
      )}
      <Competitors company={company} />
    </div>
  );
}
export function ProfileView() { return <RequireCompany>{(c) => <><PageHeader title="Company profile" description="Researched from the public website. Edit anything; your changes are preserved." /><Body company={c} /></>}</RequireCompany>; }
