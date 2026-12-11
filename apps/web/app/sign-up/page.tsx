import { Auth } from "@/components/auth";
import { supabaseConfig } from "@/lib/supabase/config";

export const metadata = { title: "Create account" };

export default function SignUp() {
  return <Auth signup demo={!supabaseConfig()} />;
}
