import { API_BASE, authenticatedFetch } from "@/lib/api";
import Link from "next/link";
import { ShieldAlert, ArrowLeft, History } from "lucide-react";

type FindingDetail = {
  id: number;
  scan_id: number;
  title: string;
  severity: string;
  category: string;
  classification: string;
  description: string;
  evidence: string;
  impact: string;
  remediation: string;
  reference: string | null;
  status: string;
  target_name: string;
  target_url: string;
  assessment_mode: string;
  created_at: string | null;
  remediation_history: {
    id: number;
    status: string;
    notes: string | null;
    updated_at: string | null;
  }[];
};

export default async function FindingPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;

  let finding: FindingDetail;

  try {
    if (!/^\d+$/.test(id)) throw new Error("Invalid ID");

    const response = await authenticatedFetch(
      `${API_BASE}/findings/${id}`,
      { cache: "no-store" }
    );

    if (!response.ok) throw new Error("Unavailable");

    finding = await response.json();
  } catch {
    return (
      <main className="p-10">
        <p>Finding unavailable.</p>
        <Link href="/" className="text-emerald-400">
          Return to dashboard
        </Link>
      </main>
    );
  }

  const panel =
    "rounded-xl border border-slate-800 bg-[#111827] p-6";

  return (
    <main className="mx-auto min-h-screen max-w-5xl space-y-6 p-6">

      <Link
        href={`/?scan=${finding.scan_id}#findings`}
        className="flex items-center gap-2 text-emerald-400"
      >
        <ArrowLeft size={18} />
        Back to assessment
      </Link>

      <header className={panel}>
        <ShieldAlert size={36} className="mb-4 text-amber-400" />

        <h1 className="text-3xl font-bold">{finding.title}</h1>

        <div className="mt-4 flex flex-wrap gap-3 text-sm">
          <span className="rounded bg-amber-950 px-3 py-2 capitalize text-amber-400">
            {finding.severity}
          </span>
          <span className="rounded bg-slate-800 px-3 py-2 capitalize">
            {finding.status.replaceAll("_", " ")}
          </span>
          <span className="rounded bg-slate-800 px-3 py-2">
            {finding.classification.replaceAll("_", " ")}
          </span>
        </div>

        <p className="mt-5 text-slate-400">{finding.target_name}</p>
        <p className="break-all text-slate-400">{finding.target_url}</p>
        <p className="mt-2 text-xs text-slate-500">
          Assessment source: {finding.assessment_mode}
        </p>
      </header>

      {[
        ["Description", finding.description],
        ["Category", finding.category],
        ["Potential Impact", finding.impact],
        ["Recommended Remediation", finding.remediation]
      ].map(([label, value]) => (
        <section key={label} className={panel}>
          <h2 className="mb-3 text-xl font-semibold">{label}</h2>
          <p className="text-slate-300">{value}</p>
        </section>
      ))}

      <section className={panel}>
        <h2 className="mb-3 text-xl font-semibold">Supporting Evidence</h2>
        <pre className="whitespace-pre-wrap break-words rounded-lg bg-black/30 p-4 text-emerald-300">
          {finding.evidence}
        </pre>
      </section>

      {finding.reference?.startsWith("https://") && (
        <section className={panel}>
          <h2 className="mb-3 text-xl font-semibold">Security Reference</h2>
          <a
            href={finding.reference}
            target="_blank"
            rel="noopener noreferrer"
            className="break-all text-emerald-400"
          >
            {finding.reference}
          </a>
        </section>
      )}

      <section className={panel}>
        <h2 className="mb-5 flex gap-2 text-xl font-semibold">
          <History /> Remediation History
        </h2>

        {finding.remediation_history.length === 0 && (
          <p className="text-slate-400">No remediation updates yet.</p>
        )}

        {finding.remediation_history.map(record => (
          <article key={record.id} className="border-t border-slate-700 py-4">
            <p className="capitalize font-semibold text-emerald-400">
              {record.status.replaceAll("_", " ")}
            </p>
            <p className="mt-2 text-slate-300">
              {record.notes || "No notes supplied."}
            </p>
            <p className="mt-2 text-xs text-slate-500">
              {record.updated_at
                ? new Date(record.updated_at).toLocaleString("en-IN")
                : ""}
            </p>
          </article>
        ))}
      </section>

    </main>
  );
}

