"use server";

import { z } from "zod";
import { supabaseConfig } from "@/lib/supabase/config";
import { supabaseServer } from "@/lib/supabase/server";

const credentials = z.object({
  email: z.string().trim().email().max(254),
  password: z.string().min(8).max(72),
});

export async function authenticate(signup: boolean, form: FormData) {
  const parsed = credentials.safeParse({
    email: form.get("email"),
    password: form.get("password"),
  });
  if (!parsed.success)
    return { error: "Enter a valid email and a password of 8 to 72 characters." };
  if (!supabaseConfig()) return { error: "Supabase sign-in is unavailable." };
  const supabase = await supabaseServer({ writable: true });
  if (signup === true) {
    const siteUrl =
      process.env.NEXT_PUBLIC_SITE_URL ??
      (process.env.VERCEL_URL ? `https://${process.env.VERCEL_URL}` : "http://localhost:3000");
    const { data, error } = await supabase.auth.signUp({
      ...parsed.data,
      options: { emailRedirectTo: new URL("/auth/confirm", siteUrl).toString() },
    });
    if (error) return { error: "Couldn't create your account. Check your details and try again." };
    if (!data.session)
      return { message: "Check your email for a confirmation link, then sign in." };
  } else {
    const { error } = await supabase.auth.signInWithPassword(parsed.data);
    if (error?.code === "email_not_confirmed")
      return { error: "Confirm your email before signing in." };
    if (error) return { error: "Couldn't sign in. Check your credentials and try again." };
  }
  return { signedIn: true };
}

export async function signOut() {
  const supabase = await supabaseServer({ writable: true });
  const { error } = await supabase.auth.signOut({ scope: "local" });
  if (error) return { error: "Couldn't sign out. Try again." };
  return { signedOut: true };
}
