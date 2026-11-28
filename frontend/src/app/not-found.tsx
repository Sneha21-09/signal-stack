import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = { title: "Page not found", robots: { index: false } };
export default function NotFound() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-3 px-6 text-center">
      <p className="text-sm font-medium text-accent">404</p>
      <h1 className="text-3xl font-semibold tracking-tight">This page doesn’t exist</h1>
      <p className="max-w-md text-muted-foreground">The link may be outdated. Head back to the dashboard or the home page.</p>
      <div className="mt-2 flex gap-3"><Link className="rounded-md bg-primary px-4 py-2 text-sm text-primary-foreground" href="/dashboard">Dashboard</Link><Link className="rounded-md border px-4 py-2 text-sm" href="/">Home</Link></div>
    </main>
  );
}
