"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { authenticate } from "@/app/actions/auth";
import { setDemoSession } from "@/lib/journal";
import { Brand, Button } from "./ui";

export function Auth({
  signup,
  demo,
  expired,
}: {
  signup: boolean;
  demo: boolean;
  expired?: boolean;
}) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(
    expired ? "This confirmation link is invalid or expired." : "",
  );
  const [message, setMessage] = useState("");
  const title = signup ? "Create account" : "Sign in";

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = event.currentTarget;
    if (!form.checkValidity()) {
      setError("Enter a valid email and a password of 8 to 72 characters.");
      form.querySelector<HTMLInputElement>(":invalid")?.focus();
      return;
    }
    setBusy(true);
    setError("");
    setMessage("");
    try {
      if (demo) {
        await new Promise((resolve) => setTimeout(resolve, 350));
        if (!form.isConnected) return;
        setDemoSession(true);
      } else {
        const result = await authenticate(signup, new FormData(form));
        if (result.error) {
          setError(result.error);
          return;
        }
        if (result.message) {
          setMessage(result.message);
          form.reset();
          return;
        }
      }
      form.reset();
      router.replace("/");
    } catch {
      setError("Couldn't reach sign-in. Try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="centered">
      <form noValidate className="auth grid gap-5" onSubmit={submit}>
        <Brand />
        <div>
          <h1>{title}</h1>
          {demo && (
            <p className="muted mt-2">
              Demo only. Use sample credentials. Entries reset on refresh.
            </p>
          )}
        </div>
        <label>
          Email
          <input
            name="email"
            type="email"
            required
            maxLength={254}
            autoComplete={demo ? "off" : "email"}
            placeholder="alex@example.com"
          />
        </label>
        <label>
          Password
          <input
            name="password"
            required
            minLength={8}
            maxLength={72}
            type="password"
            autoComplete={demo || signup ? "new-password" : "current-password"}
            placeholder="At least 8 characters"
          />
        </label>
        {error && <p role="alert">{error}</p>}
        {message && <p role="status">{message}</p>}
        <Button type="submit" disabled={busy}>
          {busy ? "Please wait." : title}
        </Button>
        <Link className="text-center underline text-link" href={signup ? "/sign-in" : "/sign-up"}>
          {signup ? "Sign in" : "Create account"}
        </Link>
      </form>
    </main>
  );
}
