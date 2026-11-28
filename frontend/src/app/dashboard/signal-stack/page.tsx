import type { Metadata } from "next";
import { StackView } from "@/views/stack";

export const metadata: Metadata = { title: "Signal Stack", description: "Customers, competitors, market and internal intelligence categories.", alternates: { canonical: "/dashboard/signal-stack" } };
export default function Page() { return <StackView />; }
