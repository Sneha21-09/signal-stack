import type { Metadata } from "next";
import { CompanyProvider } from "@/components/company-provider";
import { Shell } from "@/components/shell";

export const metadata: Metadata = { robots: { index: false, follow: false, nocache: true } }; // private dashboards stay out of search

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  return <CompanyProvider><Shell>{children}</Shell></CompanyProvider>;
}
