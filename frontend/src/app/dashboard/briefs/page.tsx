import type { Metadata } from "next";
import { BriefsView } from "@/views/briefs";

export const metadata: Metadata = { title: "Monday Brief", description: "Executive briefs with summary, signals, risks, opportunities and actions.", alternates: { canonical: "/dashboard/briefs" } };
export default function Page() { return <BriefsView />; }
