import { ShieldCheck, LayoutDashboard, ListChecks, Database, Activity } from "lucide-react";

type Finding = {
  title: string;
  severity: string;
  fix: string;
};

type Dashboard = {
  status: string;
  database: string;
  findings: Finding[];
};

const levels = [
  ["Critical", "text-red-400"],
  ["High", "text-orange-400"],
  ["Medium", "text-yellow-400"],
  ["Low", "text-blue-400"],
];

export default async function Home() {
  let data: Dashboard;

  try {
    const response = await fetch(
      "http://127.0.0.1:8000/dashboard",
      { cache: "no-store" }
    );

    if (!response.ok) throw new Error("API unavailable");
    data = await response.json();
  } catch {
    return (
      <main className="p-10">
        Backend unavailable. Check the FastAPI terminal and refresh.
      </main>
    );
  }

  return (
    <div className="min-h-screen bg-[#080f1e] text-white md:flex">

      <aside className="border-r border-slate-800 bg-[#111827] p-6 md:w-64">
        <div className="mb-12 flex items-center gap-3">
          <ShieldCheck className="text-emerald-400" size={32} />
          <h1 className="text-2xl font-bold">VulnScope</h1>
        </div>

        <nav className="space-y-6 text-slate-400">
          <a href="#overview" className="flex gap-3 text-emerald-400">
            <LayoutDashboard /> Overview
          </a>
          <a href="#findings" className="flex gap-3">
            <ListChecks /> Findings
          </a>
          <a href="#system" className="flex gap-3">
            <Database /> System Status
          </a>
        </nav>
      </aside>

      <main id="overview" className="flex-1 p-6 lg:p-10">

        <h2 className="text-3xl font-bold">Security Overview</h2>
        <p className="mt-2 text-slate-400">
          Vulnerability Assessment & Remediation Dashboard
        </p>

        <div id="system" className="my-6 flex flex-wrap gap-4">
          <div className="flex items-center gap-2 rounded-lg bg-emerald-950 px-4 py-2 text-emerald-400">
            <Activity size={18} /> API: {data.status}
          </div>
          <div className="rounded-lg bg-slate-800 px-4 py-2 text-slate-300">
            Database: {data.database}
          </div>
        </div>

        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          {levels.map(([severity, color]) => {
            const count = data.findings.filter(
              (finding) => finding.severity === severity
            ).length;

            return (
              <div key={severity} className="rounded-xl border border-slate-800 bg-[#111827] p-6">
                <p className={color}>{severity}</p>
                <h3 className="mt-3 text-4xl font-bold">{count}</h3>
                <p className="mt-2 text-sm text-slate-400">Sample findings</p>
              </div>
            );
          })}
        </div>

        <section id="findings" className="mt-10 rounded-xl border border-slate-800 bg-[#111827] p-6">
          <h3 className="mb-2 text-xl font-semibold">Vulnerability Findings</h3>

          <p className="mb-6 text-sm text-slate-400">
            Demonstration data for initial development
          </p>

          {data.findings.map((finding) => (
            <details key={finding.title} className="border-t border-slate-800 py-5">
              <summary className="cursor-pointer">
                {finding.title}
                <span className="float-right text-sm text-amber-400">
                  {finding.severity}
                </span>
              </summary>
              <p className="mt-4 text-slate-400">{finding.fix}</p>
            </details>
          ))}
        </section>

      </main>
    </div>
  );
}
