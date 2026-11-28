"use client";
import { useRouter } from "next/navigation";
import * as React from "react";
import { useCompany } from "@/components/company-provider";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ErrorNote, Notice, PageHeader, Spinner } from "@/components/ui/bits";
import { Input, Label, Select, Textarea } from "@/components/ui/form";
import { api, ApiError } from "@/lib/api";
import type { Company } from "@/lib/types";

const FALLBACK_TZ = ["UTC", "Asia/Kolkata", "Europe/London", "America/New_York", "America/Los_Angeles", "Asia/Singapore", "Australia/Sydney"];
export const timezones = (): string[] => { try { return (Intl as unknown as { supportedValuesOf: (k: string) => string[] }).supportedValuesOf("timeZone"); } catch { return FALLBACK_TZ; } };

export function SetupView() {
  const router = useRouter();
  const { companies, company, select, refresh } = useCompany();
  const [f, setF] = React.useState({ name: "", url: "", industry: "", context: "", timezone: "UTC" });
  const [busy, setBusy] = React.useState(false);
  const [error, setError] = React.useState<unknown>(null);
  React.useEffect(() => { try { setF((x) => ({ ...x, timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC" })); } catch {} }, []);
  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value });

  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setError(null);
    try {
      const c = await api.post<Company>("/companies", f);
      await refresh(); select(c.id);
      router.push("/dashboard/profile");
    } catch (err) { setError(err instanceof ApiError && err.details?.length ? new Error(err.details.map((d) => `${d.field}: ${d.message}`).join("; ")) : err); }
    setBusy(false);
  };
  const remove = async (c: Company) => { if (confirm(`Delete ${c.name} and all its data?`)) { await api.del(`/companies/${c.id}`); await refresh(); } };

  return (
    <>
      <PageHeader title="Company setup" description="Tell Signal Stack who to research. It will read the public website, generate an interview, find competitors and suggest sources." />
      <div className="grid gap-6 lg:grid-cols-[1fr_320px]">
        <Card><CardContent className="pt-5">
          <ErrorNote error={error} />
          <form onSubmit={submit} className="space-y-4">
            <div className="grid gap-4 md:grid-cols-2">
              <div><Label htmlFor="name">Company name</Label><Input id="name" required value={f.name} onChange={set("name")} placeholder="MeetUniversity" /></div>
              <div><Label htmlFor="url">Website URL</Label><Input id="url" required value={f.url} onChange={set("url")} placeholder="https://www.meetuniversity.com" /></div>
              <div><Label htmlFor="industry">Industry</Label><Input id="industry" value={f.industry} onChange={set("industry")} placeholder="Education / EdTech" /></div>
              <div><Label htmlFor="tz">Timezone</Label><Select id="tz" value={f.timezone} onChange={set("timezone")}>{timezones().map((t) => <option key={t}>{t}</option>)}</Select></div>
            </div>
            <div><Label htmlFor="context">Business context</Label><Textarea id="context" rows={5} value={f.context} onChange={set("context")} placeholder="Who you serve, what you sell, where you compete, and what decisions you need intelligence for." /></div>
            <Button type="submit" disabled={busy}>{busy && <Spinner />} Create and research</Button>
          </form>
        </CardContent></Card>
        <Card><CardHeader><CardTitle>Your companies</CardTitle></CardHeader><CardContent>
          {companies.length === 0 ? <p className="text-sm text-muted-foreground">None yet.</p> : <ul className="space-y-2">{companies.map((c) => (
            <li key={c.id} className="flex items-center justify-between rounded-md border p-2 text-sm">
              <button className={`text-left ${company?.id === c.id ? "font-semibold" : ""}`} onClick={() => select(c.id)}>{c.name}<span className="block text-xs text-muted-foreground">{c.bootstrap_status}</span></button>
              <Button size="sm" variant="ghost" onClick={() => remove(c)} aria-label={`Delete ${c.name}`}>Delete</Button>
            </li>))}</ul>}
          {company?.bootstrap_message && company.bootstrap_status !== "running" && <div className="mt-3"><Notice>{company.bootstrap_message}</Notice></div>}
        </CardContent></Card>
      </div>
    </>
  );
}
