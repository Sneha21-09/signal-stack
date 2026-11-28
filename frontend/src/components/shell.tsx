"use client";
import { Activity, BookOpen, Building2, CalendarClock, FileText, Gauge, Layers, ListChecks, Menu, MessageSquareText, Newspaper, Settings, X } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import * as React from "react";
import { cn } from "@/lib/utils";
import { useFetch, useCompany } from "./company-provider";
import { Breadcrumbs, Spinner } from "./ui/bits";
import { Badge } from "./ui/badge";
import { Select } from "./ui/form";

const NAV = [
  { href: "/dashboard", label: "Overview", icon: Gauge },
  { href: "/dashboard/setup", label: "Company Setup", icon: Building2 },
  { href: "/dashboard/profile", label: "Company Profile", icon: BookOpen },
  { href: "/dashboard/interview", label: "AI Interview", icon: MessageSquareText },
  { href: "/dashboard/signal-stack", label: "Signal Stack", icon: Layers },
  { href: "/dashboard/sources", label: "Source Manager", icon: ListChecks },
  { href: "/dashboard/feed", label: "Intelligence Feed", icon: Newspaper },
  { href: "/dashboard/briefs", label: "Monday Brief", icon: FileText },
  { href: "/dashboard/automation", label: "Automation", icon: CalendarClock },
  { href: "/dashboard/settings", label: "Settings", icon: Settings },
];

export function Shell({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  const [open, setOpen] = React.useState(false);
  const { companies, company, select, loading } = useCompany();
  const ai = useFetch<{ provider: string; model: string; available: boolean; mode: string }>("/ai/status");
  React.useEffect(() => setOpen(false), [path]);
  const current = NAV.find((n) => n.href === path) ?? NAV.find((n) => n.href !== "/dashboard" && path.startsWith(n.href));
  const crumbs = [{ href: "/dashboard", label: "Dashboard" }, ...(current && current.href !== "/dashboard" ? [{ label: current.label }] : [])];

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[250px_1fr]">
      <aside className={cn("fixed inset-y-0 left-0 z-40 w-[250px] border-r bg-navy-950 text-white transition-transform lg:static lg:translate-x-0", open ? "translate-x-0" : "-translate-x-full")}>
        <div className="flex h-14 items-center justify-between px-5">
          <Link href="/" className="flex items-center gap-2 font-semibold tracking-wide" aria-label="SIGNAL STACK home">
            <Activity className="h-5 w-5 text-blue-400" /> SIGNAL STACK
          </Link>
          <button className="lg:hidden" onClick={() => setOpen(false)} aria-label="Close menu"><X className="h-5 w-5" /></button>
        </div>
        <nav className="space-y-0.5 px-3 py-2" aria-label="Primary">
          {NAV.map(({ href, label, icon: Icon }) => {
            const active = href === "/dashboard" ? path === href : path.startsWith(href);
            return (
              <Link key={href} href={href} aria-current={active ? "page" : undefined} className={cn("flex items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors", active ? "bg-white/10 font-medium text-white" : "text-slate-300 hover:bg-white/5 hover:text-white")}>
                <Icon className="h-4 w-4" /> {label}
              </Link>
            );
          })}
        </nav>
        <p className="absolute bottom-4 left-5 text-[11px] text-slate-400">Intelligence that drives decisions.</p>
      </aside>
      {open && <div className="fixed inset-0 z-30 bg-black/40 lg:hidden" onClick={() => setOpen(false)} aria-hidden />}
      <div className="min-w-0">
        <header className="sticky top-0 z-20 flex h-14 items-center gap-3 border-b bg-background/90 px-4 backdrop-blur lg:px-8">
          <button className="lg:hidden" onClick={() => setOpen(true)} aria-label="Open menu"><Menu className="h-5 w-5" /></button>
          <div className="hidden md:block"><Breadcrumbs items={crumbs} /></div>
          <div className="ml-auto flex items-center gap-3">
            {company?.bootstrap_status === "running" && <Badge tone="blue" className="gap-1.5"><Spinner className="h-3 w-3" /> {company.bootstrap_message || "Working"}</Badge>}
            {ai.data && <Badge tone={ai.data.available ? "green" : "amber"} title={ai.data.available ? `${ai.data.provider}:${ai.data.model}` : "No AI provider reachable; heuristic mode"}>{ai.data.available ? `AI: ${ai.data.provider}` : "Heuristic mode"}</Badge>}
            {loading ? <Spinner /> : companies.length > 0 && (
              <Select aria-label="Active company" className="w-48" value={company?.id ?? ""} onChange={(e) => select(Number(e.target.value))}>
                {companies.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </Select>
            )}
          </div>
        </header>
        <main className="mx-auto max-w-6xl px-4 py-8 lg:px-8">{children}</main>
      </div>
    </div>
  );
}
