import { ImageResponse } from "next/og";

export const alt = "FitConnect daily fitness journal";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function OpenGraphImage() {
  return new ImageResponse(
    <div
      style={{
        display: "flex",
        width: "100%",
        height: "100%",
        flexDirection: "column",
        justifyContent: "center",
        padding: "0 100px",
        background: "#eff6ff",
        color: "#172554",
        fontFamily: "sans-serif",
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          width: 88,
          height: 88,
          marginBottom: 32,
          borderRadius: 20,
          background: "#2563eb",
          color: "#fff",
          fontSize: 50,
          fontWeight: 700,
        }}
      >
        F
      </div>
      <div style={{ fontSize: 104, fontWeight: 700, letterSpacing: -5 }}>FitConnect</div>
      <div style={{ marginTop: 18, color: "#334155", fontSize: 34 }}>
        Your daily journal for meals, workouts, weight, and sleep
      </div>
    </div>,
    size,
  );
}
