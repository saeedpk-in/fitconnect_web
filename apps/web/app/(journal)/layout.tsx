import type { Metadata } from "next";
import { JournalProvider } from "@/lib/journal";
import { supabaseConfig } from "@/lib/supabase/config";
import { loadJournal } from "@/lib/supabase/journal";

export const metadata: Metadata = { robots: { index: false, follow: false } };

export default async function JournalLayout({ children }: { children: React.ReactNode }) {
  const live = supabaseConfig() ? await loadJournal() : undefined;
  return <JournalProvider live={live}>{children}</JournalProvider>;
}
