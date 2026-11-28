import type { Metadata } from "next";
import { SourcesView } from "@/views/sources";

export const metadata: Metadata = { title: "Source Manager", description: "Discover, approve, reject, add and monitor intelligence sources.", alternates: { canonical: "/dashboard/sources" } };
export default function Page() { return <SourcesView />; }
