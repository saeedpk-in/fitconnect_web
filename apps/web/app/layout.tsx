import { GeistSans } from "geist/font/sans";
import "./globals.css";

export const metadata = { title: "FitConnect", description: "Your daily fitness journal" };

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={GeistSans.className}>
      <body>{children}</body>
    </html>
  );
}
