import type { ComponentProps } from "react";
import Link from "next/link";
import DashboardContent from "./dashboard-content";
import { requireUser, DEMO_MODE } from "@/lib/api";
import { logoutUser } from "./auth-actions";

export const dynamic = "force-dynamic";

export default async function Page(
  props: ComponentProps<typeof DashboardContent>
) {
  const user = await requireUser();

  return (
    <>
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 bg-slate-950 px-6 py-4 text-white">
        <nav aria-label="Main navigation" className="flex items-center gap-6">
          <Link href="/" aria-current="page" className="font-semibold text-cyan-400">
            Dashboard
          </Link>

          <Link href="/reports" className="text-slate-300 hover:text-cyan-400">
            Reports
          </Link>
        </nav>

        <div className="flex items-center gap-4">
          <span className="max-w-48 truncate text-sm text-slate-300">
            {user.name}
          </span>

          <form action={logoutUser}>
            <button className="rounded-lg border border-slate-600 px-4 py-2 text-sm hover:bg-slate-800">
              Logout
            </button>
          </form>
        </div>
      </header>

      <div className="border-b border-cyan-900 bg-cyan-950 px-6 py-3 text-sm text-cyan-200">
        Fixture assessment mode: results are based on controlled observations, not live website scans.
      </div>

      {DEMO_MODE && (
        <div className="border-b border-slate-800 bg-slate-900 px-6 py-3 text-sm text-slate-300">
          Guest demo · 30-minute session · 8 assessments (including the sample), 8 reports,
          40 remediation updates. No personal data or website scanning.
        </div>
      )}
      <DashboardContent {...props} />
    </>
  );
}
