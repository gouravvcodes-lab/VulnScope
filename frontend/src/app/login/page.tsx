import { loginUser, registerUser, startDemo } from "../auth-actions";
import { DEMO_MODE } from "@/lib/api";

export const maxDuration = 120;

export default async function LoginPage({
  searchParams,
}: {
  searchParams: Promise<{ error?: string }>;
}) {
  const { error } = await searchParams;

  const input = "w-full rounded-lg border border-slate-700 bg-slate-950 p-3 text-white";
  const button = "w-full rounded-lg bg-cyan-600 p-3 font-semibold text-white hover:bg-cyan-500";

  return (
    <main className="min-h-screen bg-slate-950 px-6 py-16 text-white">
      <div className="mx-auto max-w-4xl">
        <h1 className="mb-2 text-4xl font-bold text-cyan-400">
          VulnScope
        </h1>
        <p className="mb-8 text-slate-400">
          Security assessment and vulnerability management
        </p>

        {DEMO_MODE ? (
          <section className="max-w-xl rounded-xl border border-slate-800 bg-slate-900 p-6">
            <h2 className="text-2xl font-semibold">Explore the live demo</h2>
            <p className="my-4 text-slate-300">
              Try the real dashboard with synthetic findings, run fixture assessments,
              update remediation status and download PDF reports. No account required.
            </p>
            <p className="mb-4 text-sm text-slate-400">
              Your private guest session lasts 30 minutes and uses a fixed demo target.
              Usage limits apply. This does not scan real websites.
            </p>
            {error && <p role="alert" className="mb-4 text-amber-300">
              The demo may be starting up or at capacity. Please try again shortly.
            </p>}
            <form action={startDemo}>
              <button className={button}>Launch interactive demo</button>
            </form>
          </section>
        ) : <>
        {error && (
          <p role="alert" className="mb-6 rounded-lg bg-red-950 p-4 text-red-200">
            {error === "register"
              ? "Registration failed. Check your details and password length."
              : "Unable to sign in. Check your credentials."}
          </p>
        )}

        <div className="grid gap-6 md:grid-cols-2">
          <form action={loginUser} className="space-y-4 rounded-xl border border-slate-800 bg-slate-900 p-6">
            <h2 className="text-2xl font-semibold">Sign in</h2>

            <label className="block">
              Email
              <input name="email" type="email" required autoComplete="username" className={input} />
            </label>

            <label className="block">
              Password
              <input name="password" type="password" required autoComplete="current-password" className={input} />
            </label>

            <button className={button}>Sign in</button>
          </form>

          <form action={registerUser} className="space-y-4 rounded-xl border border-slate-800 bg-slate-900 p-6">
            <h2 className="text-2xl font-semibold">Create account</h2>

            <label className="block">
              Name
              <input name="name" required maxLength={120} autoComplete="name" className={input} />
            </label>

            <label className="block">
              Email
              <input name="email" type="email" required autoComplete="email" className={input} />
            </label>

            <label className="block">
              Password (at least 15 characters)
              <input name="password" type="password" required minLength={15} maxLength={128} autoComplete="new-password" className={input} />
            </label>

            <button className={button}>Create account</button>
          </form>
        </div>
        </>}
      </div>
    </main>
  );
}
