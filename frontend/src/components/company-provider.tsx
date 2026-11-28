"use client";
import * as React from "react";
import { api } from "@/lib/api";
import type { Company } from "@/lib/types";

interface Ctx { companies: Company[]; company: Company | null; loading: boolean; select: (id: number) => void; refresh: () => Promise<void> }
const C = React.createContext<Ctx>({ companies: [], company: null, loading: true, select: () => {}, refresh: async () => {} });
export const useCompany = () => React.useContext(C);

export function CompanyProvider({ children }: { children: React.ReactNode }) {
  const [companies, setCompanies] = React.useState<Company[]>([]);
  const [activeId, setActiveId] = React.useState<number | null>(null);
  const [loading, setLoading] = React.useState(true);

  const refresh = React.useCallback(async () => {
    try {
      const list = await api.get<Company[]>("/companies");
      setCompanies(list);
      setActiveId((cur) => {
        let saved: number | null = null;
        try { saved = Number(localStorage.getItem("ss.company")) || null; } catch {}
        const id = cur ?? saved;
        return list.some((c) => c.id === id) ? id : list[0]?.id ?? null;
      });
    } catch { /* surfaced by pages through their own requests */ }
    setLoading(false);
  }, []);

  React.useEffect(() => { refresh(); }, [refresh]);
  const company = companies.find((c) => c.id === activeId) ?? null;
  React.useEffect(() => {  // poll while background research runs
    if (company?.bootstrap_status !== "running") return;
    const t = setInterval(refresh, 2500);
    return () => clearInterval(t);
  }, [company?.bootstrap_status, refresh]);

  const select = (id: number) => { setActiveId(id); try { localStorage.setItem("ss.company", String(id)); } catch {} };
  return <C.Provider value={{ companies, company, loading, select, refresh }}>{children}</C.Provider>;
}

/** Fetch helper with loading/error/reload. Pass null to skip. */
export function useFetch<T>(path: string | null, deps: unknown[] = []) {
  const [data, setData] = React.useState<T | null>(null);
  const [error, setError] = React.useState<unknown>(null);
  const [loading, setLoading] = React.useState(!!path);
  const load = React.useCallback(async () => {
    if (!path) return;
    try { setData(await api.get<T>(path)); setError(null); } catch (e) { setError(e); }
    setLoading(false);
  }, [path]);
  React.useEffect(() => { setLoading(!!path); load(); // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [load, ...deps]);
  return { data, error, loading, reload: load, setData };
}
