"use client";
import * as React from "react";
import { useCompany } from "@/components/company-provider";
import { RequireCompany } from "@/components/require-company";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { ErrorNote, Notice, PageHeader, Spinner } from "@/components/ui/bits";
import { Input, Label, Select, Textarea } from "@/components/ui/form";
import { api } from "@/lib/api";
import type { Company } from "@/lib/types";
import { timezones } from "./setup";

const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
function Body({ company }: { company: Company }) {
  const { refresh } = useCompany();
  const [f, setF] = React.useState(company); const [regen, setRegen] = React.useState(true);
  const [busy, setBusy] = React.useState(false); const [err, setErr] = React.useState<unknown>(null); const [saved, setSaved] = React.useState(false);
  React.useEffect(() => setF(company), [company.id]); // eslint-disable-line react-hooks/exhaustive-deps
  const ctxChanged = f.name !== company.name || f.url !== company.url || f.industry !== company.industry || f.context !== company.context;
  const save = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setErr(null); setSaved(false);
    try { await api.patch(`/companies/${company.id}?regenerate=${ctxChanged && regen}`, { name: f.name, url: f.url, industry: f.industry, context: f.context, timezone: f.timezone, monitoring_frequency: f.monitoring_frequency, brief_weekday: f.brief_weekday, brief_hour: f.brief_hour }); await refresh(); setSaved(true); } catch (x) { setErr(x); }
    setBusy(false);
  };
  const set = (k: keyof Company) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => setF({ ...f, [k]: ["brief_weekday", "brief_hour"].includes(k) ? Number(e.target.value) : e.target.value });
  return (
    <>
      <PageHeader title="Settings" description="Company information, timezone, monitoring frequency and schedule." />
      <Card><CardContent className="pt-5"><ErrorNote error={err} />{saved && <Notice tone="blue">Saved.{ctxChanged ? "" : " Schedules were updated."}</Notice>}
        <form onSubmit={save} className="space-y-4">
          <div className="grid gap-4 md:grid-cols-2">
            <div><Label htmlFor="n">Company name</Label><Input id="n" required value={f.name} onChange={set("name")} /></div>
            <div><Label htmlFor="u">Website</Label><Input id="u" required value={f.url} onChange={set("url")} /></div>
            <div><Label htmlFor="i">Industry</Label><Input id="i" value={f.industry} onChange={set("industry")} /></div>
            <div><Label htmlFor="tz">Timezone</Label><Select id="tz" value={f.timezone} onChange={set("timezone")}>{[...new Set([f.timezone, ...timezones()])].map((t) => <option key={t}>{t}</option>)}</Select></div>
            <div><Label htmlFor="fq">Monitoring frequency</Label><Select id="fq" value={f.monitoring_frequency} onChange={set("monitoring_frequency")}><option value="weekly">Weekly</option><option value="daily">Daily</option></Select></div>
            <div className="grid grid-cols-2 gap-3"><div><Label htmlFor="d">Brief day</Label><Select id="d" value={f.brief_weekday} onChange={set("brief_weekday")}>{DAYS.map((d, i) => <option key={d} value={i}>{d}</option>)}</Select></div>
              <div><Label htmlFor="h">Hour (0–23)</Label><Input id="h" type="number" min={0} max={23} value={f.brief_hour} onChange={set("brief_hour")} /></div></div>
          </div>
          <div><Label htmlFor="c">Business context</Label><Textarea id="c" rows={5} value={f.context} onChange={set("context")} /></div>
          {ctxChanged && <label className="flex items-start gap-2 text-sm"><input type="checkbox" className="mt-1" checked={regen} onChange={(e) => setRegen(e.target.checked)} /><span>Regenerate interview questions, competitor suggestions and source suggestions for the new context. Approved sources and competitors are kept; unapproved suggestions are replaced.</span></label>}
          <Button type="submit" disabled={busy}>{busy && <Spinner />} Save changes</Button>
        </form></CardContent></Card>
    </>
  );
}
export function SettingsView() { return <RequireCompany>{(c) => <Body company={c} />}</RequireCompany>; }
