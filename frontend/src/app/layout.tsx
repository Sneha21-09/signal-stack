import type { Metadata, Viewport } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const inter = Inter({ subsets: ["latin"], display: "swap", variable: "--font-inter" });
const site = process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000";

export const metadata: Metadata = {
  metadataBase: new URL(site),
  title: { default: "SIGNAL STACK: Intelligence that drives decisions", template: "%s | SIGNAL STACK" },
  description: "SIGNAL STACK researches your company, monitors customers, competitors and markets from public sources, and delivers an evidence-backed Monday executive brief.",
  applicationName: "SIGNAL STACK",
  alternates: { canonical: "/" },
  openGraph: { type: "website", siteName: "SIGNAL STACK", title: "SIGNAL STACK: Intelligence that drives decisions", description: "Evidence-backed company intelligence and executive briefings.", url: "/" },
  twitter: { card: "summary_large_image", title: "SIGNAL STACK", description: "Intelligence that drives decisions." },
};
export const viewport: Viewport = { themeColor: "#0A1A33", width: "device-width", initialScale: 1 };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={inter.variable}>
      <body className="font-sans" style={{ fontFamily: "var(--font-inter), system-ui, sans-serif" }}>{children}</body>
    </html>
  );
}
