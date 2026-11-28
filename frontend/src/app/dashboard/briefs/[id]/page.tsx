import type { Metadata } from "next";
import { BriefDetailView } from "@/views/brief-detail";

export const metadata: Metadata = { title: "Brief", description: "Executive intelligence brief.", alternates: { canonical: "/dashboard/briefs" } };
export default function Page({ params }: { params: { id: string } }) { return <BriefDetailView id={Number(params.id)} />; }
