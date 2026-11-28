import type { Metadata } from "next";
import { OverviewView } from "@/views/overview";

export const metadata: Metadata = { title: "Overview", description: "Intelligence KPIs, important developments, opportunities, risks and recent activity.", alternates: { canonical: "/dashboard" } };
export default function Page() { return <OverviewView />; }
