import Link from "next/link";
import type { ComponentProps } from "react";
import DashboardContent from "./dashboard-content";
import { requireUser } from "@/lib/api";
import { logoutUser } from "./auth-actions";

export const dynamic = "force-dynamic";

export default async function Page(
  props: ComponentProps<typeof DashboardContent>
) {
  const user = await requireUser();

  return (
    <>
      <header className="flex items-center justify-end gap-4 border-b border-slate-800 bg-slate-950 px-6 py-3 text-white">
        <span className="text-sm">{user.name}</span>

        <Link href="/reports" className="text-cyan-400">Reports</Link>
        <form action={logoutUser}>
          <button className="rounded-lg border border-slate-600 px-4 py-2 text-sm hover:bg-slate-800">
            Logout
          </button>
        </form>
      </header>

      <DashboardContent {...props} />
    </>
  );
}

