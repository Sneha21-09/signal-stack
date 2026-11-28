import { Activity, FileText, Layers, ShieldCheck } from "lucide-react";
import Link from "next/link";

const features = [
  { icon: Layers, title: "Four-category Signal Stack", text: "Customers, competitors, market and internal files, generated from your company context and interview answers." },
  { icon: ShieldCheck, title: "Evidence, not guesses", text: "Every signal links to its source, separates verified fact from interpretation and carries reliability, evidence and relevance scores." },
  { icon: FileText, title: "Monday Brief", text: "An executive report with risks, opportunities, actions, a watchlist and a source appendix. Thin sections say so." },
  { icon: Activity, title: "Polite automation", text: "Weekly briefs and monthly source-health audits that respect robots.txt and rate limits, with full execution logs." },
];
const jsonLd = {
  "@context": "https://schema.org", "@type": "SoftwareApplication", name: "SIGNAL STACK", applicationCategory: "BusinessApplication", operatingSystem: "Web",
  description: "AI company intelligence and executive briefing platform.", offers: { "@type": "Offer", price: "0", priceCurrency: "USD" },
};

export default function Home() {
  return (
    <div className="min-h-screen bg-background">
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }} />
      <header className="mx-auto flex max-w-6xl items-center justify-between px-6 py-5">
        <span className="flex items-center gap-2 font-semibold tracking-wide"><Activity className="h-5 w-5 text-accent" aria-hidden /> SIGNAL STACK</span>
        <nav aria-label="Main"><Link href="/dashboard" className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90">Open dashboard</Link></nav>
      </header>
      <main>
        <section className="mx-auto max-w-4xl px-6 pb-16 pt-16 text-center">
          <p className="mb-3 text-sm font-medium uppercase tracking-widest text-accent">Intelligence that drives decisions</p>
          <h1 className="text-4xl font-semibold tracking-tight text-navy-900 md:text-5xl">Know what changed before your Monday meeting</h1>
          <p className="mx-auto mt-5 max-w-2xl text-lg text-muted-foreground">SIGNAL STACK researches your company, discovers the public sources that matter, ranks what it finds and writes an executive brief you can trace back to evidence.</p>
          <div className="mt-8 flex justify-center gap-3">
            <Link href="/dashboard/setup" className="rounded-md bg-accent px-5 py-2.5 text-sm font-medium text-accent-foreground hover:bg-accent/90">Set up your company</Link>
            <Link href="/dashboard" className="rounded-md border bg-card px-5 py-2.5 text-sm font-medium hover:bg-secondary">View dashboard</Link>
          </div>
          <svg role="img" aria-label="Diagram of four signal layers (customers, competitors, market, internal) feeding one executive brief" viewBox="0 0 520 120" className="mx-auto mt-12 w-full max-w-xl">
            {["Customers", "Competitors", "Market", "Internal"].map((l, i) => (<g key={l}><rect x={10 + i * 125} y="10" width="115" height="38" rx="6" fill="#fff" stroke="#D5DCE8" /><text x={67 + i * 125} y="34" textAnchor="middle" fontSize="12" fill="#0F2547">{l}</text><path d={`M${67 + i * 125} 48 L260 92`} stroke="#1F5FBF" strokeOpacity=".5" fill="none" /></g>))}
            <rect x="170" y="88" width="180" height="28" rx="6" fill="#0F2547" /><text x="260" y="106" textAnchor="middle" fontSize="12" fill="#fff">Monday Brief</text>
          </svg>
        </section>
        <section aria-labelledby="features" className="border-t bg-card">
          <div className="mx-auto max-w-6xl px-6 py-14">
            <h2 id="features" className="mb-8 text-center text-2xl font-semibold tracking-tight">Built for decisions you can defend</h2>
            <ul className="grid gap-5 md:grid-cols-2">{features.map(({ icon: Icon, title, text }) => (
              <li key={title} className="rounded-lg border p-5 shadow-card"><Icon className="mb-3 h-5 w-5 text-accent" aria-hidden /><h3 className="font-semibold">{title}</h3><p className="mt-1 text-sm text-muted-foreground">{text}</p></li>))}</ul>
          </div>
        </section>
      </main>
      <footer className="mx-auto max-w-6xl px-6 py-8 text-xs text-muted-foreground">© SIGNAL STACK. Public-source intelligence only; respects robots.txt.</footer>
    </div>
  );
}
