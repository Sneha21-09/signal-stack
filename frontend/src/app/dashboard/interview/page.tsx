import type { Metadata } from "next";
import { InterviewView } from "@/views/interview";

export const metadata: Metadata = { title: "AI Interview", description: "Adaptive, company-specific questions that tune what Signal Stack monitors.", alternates: { canonical: "/dashboard/interview" } };
export default function Page() { return <InterviewView />; }
