import { Auth } from "@/components/auth";
import { supabaseConfig } from "@/lib/supabase/config";

export default function SignUp() {
  return <Auth signup demo={!supabaseConfig()} />;
}
