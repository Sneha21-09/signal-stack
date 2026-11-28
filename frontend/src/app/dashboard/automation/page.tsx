import type { Metadata } from "next";
import { AutomationView } from "@/views/automation";

export const metadata: Metadata = { title: "Automation", description: "Weekly brief and monthly source-health audit scheduling, logs and manual runs.", alternates: { canonical: "/dashboard/automation" } };
export default function Page() { return <AutomationView />; }
