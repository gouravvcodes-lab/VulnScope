import { API_BASE, DEMO_MODE, authenticatedFetch } from "@/lib/api";
import Link from "next/link";
import {
  ShieldCheck, Activity, Database, LayoutDashboard,
  Target, History, ListChecks, Play
} from "lucide-react";

import {
  registerTarget, runAssessment,
  updateFinding, archiveTarget
} from "./actions";

type TargetItem = {
  id: number;
  name: string;
  url: string;
  scope: string | null;
  status: string;
  authorisation_confirmed: boolean;
};

type Scan = {
  id: number;
  target_name: string;
  status: string;
  assessment_mode: string;
  total_findings: number;
  started_at: string | null;
};

type Finding = {
  id: number;
  scan_id: number;
  title: string;
  category: string;
  severity: string;
  classification: string;
  description: string;
  evidence: string;
  impact: string;
  remediation: string;
  reference: string | null;
  status: string;
};

type Dashboard = {
  status: string;
  database: string;
  summary: {
    targets: number;
    active_targets: number;
    scans: number;
    completed_scans: number;
    findings: number;
  };
  severity_counts: Record<string, number>;
  status_counts: Record<string, number>;
  selected_scan: Scan | null;
  targets: TargetItem[];
  history: Scan[];
  findings: Finding[];
};

const levels = [
  ["critical", "text-rose-400"],
  ["high", "text-orange-400"],
  ["medium", "text-yellow-400"],
  ["low", "text-sky-400"],
  ["informational", "text-slate-400"],
];

const panel =
  "rounded-xl border border-slate-800 bg-[#111827] p-6";

const field =
  "w-full rounded-lg border border-slate-700 bg-slate-900 p-3 text-white";

const button =
  "rounded-lg bg-emerald-600 px-4 py-3 font-semibold text-white hover:bg-emerald-500";

function formatLabel(value: string) {
  return value.replaceAll("_", " ");
}

export default async function Home({
  searchParams,
}: {
  searchParams: Promise<{
    scan?: string;
    notice?: string;
    error?: string;
  }>;
}) {
  const params = await searchParams;
  const scanId =
    typeof params.scan === "string" && /^\d+$/.test(params.scan)
      ? params.scan
      : "";

  let data: Dashboard;

  try {
    const response = await authenticatedFetch(
      `${API_BASE}/dashboard${scanId ? `?scan_id=${scanId}` : ""}`,
      { cache: "no-store" }
    );

    if (!response.ok) throw new Error("API unavailable");
    data = await response.json();
  } catch {
    return (
      <main className="p-10">
        <h1 className="text-2xl font-bold">Dashboard unavailable</h1>
        <p className="mt-2 text-slate-400">
          Check FastAPI and PostgreSQL, then refresh.
        </p>
        <Link href="/" className="mt-4 block text-emerald-400">
          Reload dashboard
        </Link>
      </main>
    );
  }

  return (
    <div className="min-h-screen bg-[#080f1e] text-white md:flex">

      <aside className="border-r border-slate-800 bg-[#111827] p-6 md:w-60 md:shrink-0">
        <div className="mb-10 flex items-center gap-3">
          <ShieldCheck size={30} className="text-emerald-400" />
          <span className="text-2xl font-bold">VulnScope</span>
        </div>

        <nav className="space-y-5 text-sm text-slate-300">
          <a href="#overview" className="flex gap-3">
            <LayoutDashboard size={18} /> Overview
          </a>
          <a href="#targets" className="flex gap-3">
            <Target size={18} /> Targets
          </a>
          <a href="#assessment" className="flex gap-3">
            <Play size={18} /> New Assessment
          </a>
          <a href="#history" className="flex gap-3">
            <History size={18} /> Assessment History
          </a>
          <a href="#findings" className="flex gap-3">
            <ListChecks size={18} /> Findings & Remediation
          </a>
        </nav>
      </aside>

      <main id="overview" className="min-w-0 flex-1 space-y-8 p-5 lg:p-10">

        <header>
          <h1 className="text-3xl font-bold">Security Overview</h1>
          <p className="mt-2 text-slate-400">
            Assessment management and vulnerability remediation
          </p>

          <div className="mt-5 flex flex-wrap gap-3 text-sm">
            <span className="flex items-center gap-2 rounded-lg bg-emerald-950 p-3 text-emerald-400">
              <Activity size={16} /> API online
            </span>
            <span className="flex items-center gap-2 rounded-lg bg-emerald-950 p-3 text-emerald-400">
              <Database size={16} /> {data.database}
            </span>
          </div>
        </header>

        {params.notice && (
          <p className="rounded-lg bg-emerald-950 p-4 text-emerald-300">
            {params.notice}
          </p>
        )}

        {params.error && (
          <p className="rounded-lg bg-red-950 p-4 text-red-300">
            {params.error}
          </p>
        )}

        <div className="grid gap-4 sm:grid-cols-3">
          {[
            ["Active Targets", data.summary.active_targets],
            ["Total Assessments", data.summary.scans],
            ["Completed Assessments", data.summary.completed_scans]
          ].map(([label, value]) => (
            <article key={label} className={panel}>
              <p className="text-slate-400">{label}</p>
              <p className="mt-3 text-4xl font-bold">{value}</p>
            </article>
          ))}
        </div>

        <section className={panel}>
          <h2 className="text-xl font-bold">Severity Distribution</h2>
          <p className="mt-2 text-sm text-slate-400">
            {data.selected_scan
              ? `Assessment #${data.selected_scan.id} - ${data.selected_scan.assessment_mode}`
              : "No completed assessments"}
          </p>

          <div className="mt-6 grid grid-cols-2 gap-4 xl:grid-cols-5">
            {levels.map(([level, color]) => (
              <div key={level} className="rounded-lg bg-slate-900 p-4">
                <p className={`capitalize ${color}`}>{level}</p>
                <p className="mt-2 text-3xl font-bold">
                  {data.severity_counts[level] || 0}
                </p>
              </div>
            ))}
          </div>
        </section>

        <section id="targets" className={panel}>
          <h2 className="mb-5 text-xl font-bold">Target Management</h2>

          {DEMO_MODE ? <p className="text-sm text-slate-400">The public demo uses the preloaded synthetic target.</p> : (
          <form action={registerTarget} className="grid gap-4 md:grid-cols-2">
            <label className="space-y-2">
              <span>Target name</span>
              <input name="name" required maxLength={150} className={field} placeholder="Demo application" />
            </label>

            <label className="space-y-2">
              <span>Target URL</span>
              <input name="url" type="url" required className={field} placeholder="https://example.invalid" />
            </label>

            <label className="space-y-2 md:col-span-2">
              <span>Permitted scope</span>
              <input name="scope" defaultValue="/" required className={field} />
            </label>

            <label className="flex items-center gap-3 text-sm md:col-span-2">
              <input name="authorisation_confirmed" type="checkbox" required />
              I confirm that I am authorised to assess this target.
            </label>

            <button className={button}>Register Target</button>
          </form>)}

          <div className="mt-6 space-y-3">
            {data.targets.map((target) => (
              <article key={target.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-700 p-4">
                <div>
                  <p className="font-semibold">{target.name}</p>
                  <p className="break-all text-sm text-slate-400">{target.url}</p>
                  <p className="mt-1 text-xs capitalize text-slate-400">{target.status}</p>
                </div>

                {!DEMO_MODE && target.status === "active" && (
                  <form action={archiveTarget}>
                    <input type="hidden" name="target_id" value={target.id} />
                    <button className="rounded border border-slate-600 px-3 py-2 text-sm">
                      Archive
                    </button>
                  </form>
                )}
              </article>
            ))}
          </div>
        </section>

        <section id="assessment" className={panel}>
          <h2 className="text-xl font-bold">New Assessment</h2>
          <p className="my-3 text-sm text-slate-400">
            Controlled fixture assessment. No website requests are performed.
          </p>

          <form action={runAssessment} className="grid gap-4 md:grid-cols-2">
            <label className="space-y-2">
              <span>Select target</span>
              <select name="target_id" required className={field}>
                {data.targets
                  .filter(t => t.status === "active" && t.authorisation_confirmed)
                  .map(t => <option key={t.id} value={t.id}>{t.name}</option>)}
              </select>
            </label>

            <label className="space-y-2">
              <span>Assessment profile</span>
              <select name="profile" className={field}>
                <option value="needs_review">Needs review</option>
                <option value="hardened">Hardened configuration</option>
              </select>
            </label>

            <button className={button} disabled={!data.summary.active_targets}>
              Run Assessment
            </button>
          </form>
        </section>

        <section id="history" className={panel}>
          <h2 className="mb-5 text-xl font-bold">Assessment History</h2>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-slate-400">
                <tr>
                  {["ID", "Target", "Profile", "Findings", "Status", "Action"].map(
                    label => <th key={label} className="p-3">{label}</th>
                  )}
                </tr>
              </thead>
              <tbody>
                {data.history.map(scan => (
                  <tr key={scan.id} className="border-t border-slate-800">
                    <td className="p-3">#{scan.id}</td>
                    <td className="p-3">{scan.target_name}</td>
                    <td className="p-3">{scan.assessment_mode}</td>
                    <td className="p-3">{scan.total_findings}</td>
                    <td className="p-3 capitalize">{scan.status}</td>
                    <td className="p-3">
                      {scan.status === "completed" && (
                        <Link
                          href={`/?scan=${scan.id}#findings`}
                          className="text-emerald-400"
                        >
                          View results
                        </Link>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section id="findings" className={panel}>
          <h2 className="text-xl font-bold">Findings & Remediation</h2>

          <div className="my-5 grid grid-cols-3 gap-3 text-center">
            {["open", "in_progress", "resolved"].map(status => (
              <div key={status} className="rounded-lg bg-slate-900 p-4">
                <p className="capitalize text-slate-400">{formatLabel(status)}</p>
                <p className="text-2xl font-bold">
                  {data.status_counts[status] || 0}
                </p>
              </div>
            ))}
          </div>

          {data.findings.length === 0 && (
            <p className="text-slate-400">
              No findings in the selected assessment.
              Select another assessment from history to review its results.
            </p>
          )}

          {data.findings.map(finding => (
            <details key={finding.id} className="border-t border-slate-800 py-5">
              <summary className="cursor-pointer">
                {finding.title}
                <span className="float-right capitalize text-amber-400">
                  {finding.severity}
                </span>
              </summary>

              <div className="my-4 space-y-3 text-sm text-slate-300">
                <p>{finding.description}</p>
                <p>Category: {finding.category}</p>
                <p>Classification: {formatLabel(finding.classification)}</p>
                <p><strong>Evidence:</strong> {finding.evidence}</p>
                <p><strong>Impact:</strong> {finding.impact}</p>
                <p><strong>Remediation:</strong> {finding.remediation}</p>
<Link
  href={`/findings/${finding.id}`}
  className="block text-emerald-400"
>
  View Full Finding & Remediation History
</Link>
                {finding.reference && <p>Reference: {finding.reference}</p>}
              </div>

              <form action={updateFinding} className="space-y-3">
                <input type="hidden" name="finding_id" value={finding.id} />
                <input type="hidden" name="scan_id" value={finding.scan_id} />

                <label className="block space-y-2">
                  <span>Status</span>
                  <select name="status" defaultValue={finding.status} className={field}>
                    <option value="open">Open</option>
                    <option value="in_progress">In Progress</option>
                    <option value="resolved">Resolved</option>
                  </select>
                </label>

                {!DEMO_MODE && (<label className="block space-y-2">
                  <span>Remediation notes</span>
                  <textarea name="notes" maxLength={2000} className={field} placeholder="Describe the resolution progress..." />
                </label>)}

                <button className={button}>Save Remediation</button>
              </form>
            </details>
          ))}
        </section>
      </main>
    </div>
  );
}


