import { GeistSans } from "geist/font/sans";
import type { Metadata } from "next";
import "./globals.css";

const description = "Log meals, workouts, weight, and sleep in one daily fitness journal.";

export const metadata: Metadata = {
  metadataBase: new URL(
    process.env.NEXT_PUBLIC_SITE_URL ??
      (process.env.VERCEL_URL ? `https://${process.env.VERCEL_URL}` : "http://localhost:3000"),
  ),
  title: { default: "FitConnect", template: "%s | FitConnect" },
  description,
  applicationName: "FitConnect",
  openGraph: {
    type: "website",
    siteName: "FitConnect",
    title: "FitConnect",
    description,
  },
  twitter: {
    card: "summary_large_image",
    title: "FitConnect",
    description,
    images: [{ url: "/opengraph-image", alt: "FitConnect daily fitness journal" }],
  },
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={GeistSans.className}>
      <body>{children}</body>
    </html>
  );
}
