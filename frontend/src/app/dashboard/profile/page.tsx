import type { Metadata } from "next";
import { ProfileView } from "@/views/profile";

export const metadata: Metadata = { title: "Company Profile", description: "Researched company profile with verified facts and your own notes.", alternates: { canonical: "/dashboard/profile" } };
export default function Page() { return <ProfileView />; }
