"use client";

import Link from "next/link";

export default function ErrorPage({
  reset,
}: {
  error: Error;
  reset: () => void;
}) {
  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-950 p-6 text-white">
      <section className="w-full max-w-lg rounded-xl border border-slate-800 bg-slate-900 p-8">
        <h1 className="text-2xl font-bold">Something went wrong</h1>

        <p className="mt-3 text-slate-400">
          VulnScope could not complete your request. Check that the backend is running and try again.
        </p>

        <div className="mt-6 flex flex-wrap gap-4">
          <button onClick={() => reset()} className="rounded-lg bg-cyan-600 px-4 py-2">
            Try again
          </button>

          <Link href="/login" className="rounded-lg border border-slate-700 px-4 py-2">
            Return to login
          </Link>
        </div>
      </section>
    </main>
  );
}
