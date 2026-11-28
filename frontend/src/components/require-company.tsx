"use client";
import Link from "next/link";
import { useCompany } from "./company-provider";
import { Button } from "./ui/button";
import { Empty, PageHeader } from "./ui/bits";
import { Skeleton } from "./ui/form";
import type { Company } from "@/lib/types";

export function RequireCompany({ children }: { children: (c: Company) => React.ReactNode }) {
  const { company, loading } = useCompany();
  if (loading) return <div className="space-y-3"><Skeleton className="h-8 w-64" /><Skeleton className="h-40 w-full" /></div>;
  if (!company) return <><PageHeader title="Welcome to SIGNAL STACK" description="Intelligence that drives decisions." /><Empty title="No company yet" hint="Set up your first company to start collecting intelligence." action={<Button asChild><Link href="/dashboard/setup">Set up a company</Link></Button>} /></>;
  return <>{children(company)}</>;
}
