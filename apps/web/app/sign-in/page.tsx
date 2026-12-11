import { Auth } from "@/components/auth";
import { supabaseConfig } from "@/lib/supabase/config";

export const metadata = { title: "Sign in" };

export default async function SignIn({
  searchParams,
}: {
  searchParams: Promise<{ confirmation?: string }>;
}) {
  const { confirmation } = await searchParams;
  return <Auth signup={false} demo={!supabaseConfig()} expired={confirmation === "expired"} />;
}
