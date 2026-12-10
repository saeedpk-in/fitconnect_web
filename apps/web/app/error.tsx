"use client";

import { useRouter } from "next/navigation";

export default function ErrorScreen({ reset }: { reset: () => void }) {
  const router = useRouter();
  return (
    <main className="centered">
      <div role="alert" className="grid gap-4">
        <h1>Couldn't load your journal</h1>
        <button
          type="button"
          className="primary"
          onClick={() => {
            router.refresh();
            reset();
          }}
        >
          Retry
        </button>
      </div>
    </main>
  );
}
