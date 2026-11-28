import { ImageResponse } from "next/og";

export const alt = "SIGNAL STACK: Intelligence that drives decisions";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function OG() {
  return new ImageResponse(
    (
      <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", justifyContent: "center", padding: 80, background: "#0A1A33", color: "#fff" }}>
        <div style={{ fontSize: 34, letterSpacing: 6, color: "#60A5FA" }}>SIGNAL STACK</div>
        <div style={{ fontSize: 76, fontWeight: 700, marginTop: 24, lineHeight: 1.1 }}>Intelligence that drives decisions</div>
        <div style={{ fontSize: 30, marginTop: 28, color: "#B8C4D9" }}>Evidence-backed company intelligence and executive briefs</div>
      </div>
    ),
    size,
  );
}
