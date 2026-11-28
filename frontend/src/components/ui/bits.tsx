"use client";
import { AlertTriangle, Loader2 } from "lucide-react";
import Link from "next/link";
import * as React from "react";
import { cn, label, pct } from "@/lib/utils";
import { Badge } from "./badge";
import { Card } from "./card";

export function PageHeader({ title, description, actions }: { title: string; description?: string; actions?: React.ReactNode }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-3 animate-fade-up">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
        {description && <p className="mt-1 max-w-2xl text-sm text-muted-foreground">{description}</p>}
      </div>
      <div className="flex flex-wrap items-center gap-2">{actions}</div>
    </div>
  );
}

export const Spinner = ({ className }: { className?: string }) => <Loader2 className={cn("h-4 w-4 animate-spin", className)} aria-label="Loading" />;

export function Empty({ title, hint, action }: { title: string; hint?: string; action?: React.ReactNode }) {
  return (
    <Card className="flex flex-col items-center gap-2 border-dashed p-10 text-center">
      <p className="text-sm font-medium">{title}</p>
      {hint && <p className="max-w-md text-xs text-muted-foreground">{hint}</p>}
      {action}
    </Card>
  );
}

export const ErrorNote = ({ error }: { error: unknown }) =>
  error ? (
    <div role="alert" className="mb-4 flex items-start gap-2 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
      <span>{error instanceof Error ? error.message : String(error)}</span>
    </div>
  ) : null;

export const Notice = ({ children, tone = "amber" }: { children: React.ReactNode; tone?: "amber" | "blue" }) => (
  <div className={cn("mb-4 rounded-md border px-3 py-2 text-sm", tone === "amber" ? "border-amber-200 bg-amber-50 text-amber-900" : "border-blue-100 bg-blue-50 text-blue-900")}>{children}</div>
);

export function ScoreBar({ name, value }: { name: string; value: number }) {
  return (
    <div className="min-w-[92px]">
      <div className="flex justify-between text-[10px] text-muted-foreground"><span>{name}</span><span>{pct(value)}</span></div>
      <div className="mt-0.5 h-1 rounded-full bg-secondary"><div className="h-1 rounded-full bg-accent" style={{ width: pct(value) }} /></div>
    </div>
  );
}

const TONES: Record<string, "red" | "amber" | "green" | "blue" | "neutral"> = { customer_complaint: "red", regulation: "amber", legal_risk: "red", outage_security: "red", funding: "blue", product_launch: "blue", pricing: "amber", customer_praise: "green", internal_metric: "neutral", internal_risk: "red" };
export const ClassBadge = ({ value }: { value: string }) => <Badge tone={TONES[value] ?? "neutral"}>{label(value)}</Badge>;

export function Breadcrumbs({ items }: { items: { href?: string; label: string }[] }) {
  return (
    <nav aria-label="Breadcrumb" className="text-xs text-muted-foreground">
      <ol className="flex items-center gap-1.5">
        {items.map((it, i) => (
          <li key={it.label} className="flex items-center gap-1.5">
            {it.href && i < items.length - 1 ? <Link href={it.href} className="hover:text-foreground hover:underline">{it.label}</Link> : <span aria-current={i === items.length - 1 ? "page" : undefined} className="text-foreground">{it.label}</span>}
            {i < items.length - 1 && <span aria-hidden>/</span>}
          </li>
        ))}
      </ol>
    </nav>
  );
}
