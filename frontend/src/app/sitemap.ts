import type { MetadataRoute } from "next";

// Only public marketing pages. Private dashboards are deliberately excluded.
export default function sitemap(): MetadataRoute.Sitemap {
  const base = process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000";
  return [{ url: `${base}/`, changeFrequency: "monthly", priority: 1 }];
}
