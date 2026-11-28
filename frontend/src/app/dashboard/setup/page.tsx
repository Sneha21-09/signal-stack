import type { Metadata } from "next";
import { SetupView } from "@/views/setup";

export const metadata: Metadata = { title: "Company Setup", description: "Enter your company name, website, industry and business context.", alternates: { canonical: "/dashboard/setup" } };
export default function Page() { return <SetupView />; }
