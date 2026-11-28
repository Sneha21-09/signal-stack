import type { Metadata } from "next";
import { FeedView } from "@/views/feed";

export const metadata: Metadata = { title: "Intelligence Feed", description: "Ranked developments with evidence, source links and filters.", alternates: { canonical: "/dashboard/feed" } };
export default function Page() { return <FeedView />; }
