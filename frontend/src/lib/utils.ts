import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export const cn = (...inputs: ClassValue[]) => twMerge(clsx(inputs));

/** Backend timestamps are naive UTC; make them explicit. */
export const toDate = (s?: string | null) => (s ? new Date(/Z|[+-]\d\d:?\d\d$/.test(s) ? s : s + "Z") : null);
export const fmtDate = (s?: string | null) => {
  const d = toDate(s);
  return d ? d.toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" }) : "n/a";
};
export const fmtDateTime = (s?: string | null) => {
  const d = toDate(s);
  return d ? d.toLocaleString(undefined, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "never";
};
export const pct = (n?: number | null) => (n == null ? "n/a" : `${Math.round(n * 100)}%`);
export const label = (s: string) => s.replace(/_/g, " ").replace(/^\w/, (c) => c.toUpperCase());
