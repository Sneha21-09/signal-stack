import type { Metadata } from "next";
import { SettingsView } from "@/views/settings";

export const metadata: Metadata = { title: "Settings", description: "Company information, timezone, monitoring frequency and schedule.", alternates: { canonical: "/dashboard/settings" } };
export default function Page() { return <SettingsView />; }
