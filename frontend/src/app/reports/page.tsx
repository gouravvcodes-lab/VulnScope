import Link from "next/link";
import { API_BASE, authenticatedFetch, requireUser } from "@/lib/api";

type Assessment = {
  scan_id: number;
  target_name: string;
  assessment_mode: string;
};

type Report = {
  id: number;
  scan_id: number;
  target_name: string;
  generated_at: string;
};

export default async function ReportsPage() {
  await requireUser();

  const [assessmentResponse, reportResponse] = await Promise.all([
    authenticatedFetch(`${API_BASE}/reports/assessments`),
    authenticatedFetch(`${API_BASE}/reports/`),
  ]);

  if (!assessmentResponse.ok || !reportResponse.ok) {
    throw new Error("Unable to load reports");
  }

  const assessments: Assessment[] = await assessmentResponse.json();
  const reports: Report[] = await reportResponse.json();

  const button = "rounded-lg bg-cyan-600 px-4 py-2 text-sm font-semibold text-white hover:bg-cyan-500";

  return (
    <main className="min-h-screen bg-slate-950 p-6 text-white md:p-10">
      <div className="mx-auto max-w-5xl">
        <Link href="/" className="text-cyan-400">
          Back to dashboard
        </Link>

        <h1 className="mt-6 text-3xl font-bold">Assessment Reports</h1>

        <section className="mt-8 rounded-xl border border-slate-800 bg-slate-900 p-6">
          <h2 className="mb-4 text-xl font-semibold">
            Generate a report
          </h2>

          {assessments.length === 0 && (
            <p className="text-slate-400">
              Complete an assessment to generate your first report.
            </p>
          )}

          {assessments.map((assessment) => (
            <div key={assessment.scan_id} className="flex flex-wrap items-center justify-between gap-4 border-t border-slate-800 py-4">
              <div>
                <p className="font-semibold">{assessment.target_name}</p>
                <p className="text-sm text-slate-400">
                  Assessment #{assessment.scan_id} | {assessment.assessment_mode}
                </p>
              </div>

              <form method="post" action={`/reports/generate/${assessment.scan_id}`}>
                <button className={button}>Generate PDF</button>
              </form>
            </div>
          ))}
        </section>

        <section className="mt-6 rounded-xl border border-slate-800 bg-slate-900 p-6">
          <h2 className="mb-4 text-xl font-semibold">Report history</h2>

          {reports.length === 0 && (
            <p className="text-slate-400">No reports generated yet.</p>
          )}

          {reports.map((report) => (
            <div key={report.id} className="flex flex-wrap items-center justify-between gap-4 border-t border-slate-800 py-4">
              <div>
                <p className="font-semibold">{report.target_name}</p>
                <p className="text-sm text-slate-400">
                  Report #{report.id} | Assessment #{report.scan_id}
                </p>
                <p className="text-sm text-slate-400">
                  {new Date(report.generated_at).toLocaleString()}
                </p>
              </div>

              <form method="get" action={`/reports/download/${report.id}`}>
                <button className={button}>Download PDF</button>
              </form>
            </div>
          ))}
        </section>
      </div>
    </main>
  );
}
