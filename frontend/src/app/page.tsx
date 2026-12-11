import Link from "next/link";

const navigation = [
  { label: "Overview", icon: "?", active: true },
  { label: "Incidents", icon: "?", active: false },
  { label: "Investigations", icon: "?", active: false },
  { label: "Remediations", icon: "?", active: false },
];

const metrics = [
  { label: "Total incidents", value: "0", detail: "All recorded incidents" },
  { label: "Investigating", value: "0", detail: "Currently being analyzed" },
  { label: "Resolved", value: "0", detail: "Successfully completed" },
  { label: "Awaiting review", value: "0", detail: "Require human approval" },
];

export default function Home() {
  return (
    <main className="min-h-screen bg-[#080b14] text-slate-200">
      <div className="flex min-h-screen">
        <aside className="hidden w-64 shrink-0 border-r border-[#222c40] bg-[#0c1120] px-5 py-7 md:flex md:flex-col">
          <Link href="/" className="mb-12 flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-violet-600 text-xl font-bold text-white shadow-lg shadow-violet-950/40">
              A
            </div>
            <div>
              <h1 className="text-xl font-semibold tracking-wide text-white">
                AgentX
              </h1>
              <p className="text-xs text-slate-500">AI Incident Response</p>
            </div>
          </Link>

          <p className="mb-4 px-3 text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">
            Workspace
          </p>

          <nav className="space-y-2">
            {navigation.map((item) => (
              <div
                key={item.label}
                className={`flex items-center gap-3 rounded-lg px-3 py-3 text-sm ${
                  item.active
                    ? "border border-violet-500/20 bg-violet-500/10 font-medium text-violet-300"
                    : "text-slate-400"
                }`}
              >
                <span className="text-lg">{item.icon}</span>
                {item.label}
              </div>
            ))}
          </nav>

          <div className="mt-auto rounded-xl border border-[#222c40] bg-[#101625] p-4">
            <div className="mb-2 flex items-center gap-2">
              <span className="h-2 w-2 rounded-full bg-emerald-400" />
              <span className="text-xs font-medium text-emerald-300">
                Platform workspace
              </span>
            </div>
            <p className="text-xs leading-5 text-slate-500">
              Your incident response workspace is ready.
            </p>
          </div>
        </aside>

        <section className="min-w-0 flex-1">
          <header className="flex h-20 items-center justify-between border-b border-[#222c40] px-6 md:px-10">
            <div>
              <p className="text-xs text-slate-500">Workspace / Overview</p>
              <h2 className="mt-1 text-lg font-semibold text-white">
                Dashboard
              </h2>
            </div>

            <div className="flex items-center gap-3">
              <span className="hidden rounded-full border border-[#26334a] bg-[#101625] px-3 py-1.5 text-xs text-slate-400 sm:inline-flex">
                Development environment
              </span>
              <div className="flex h-9 w-9 items-center justify-center rounded-full border border-violet-500/30 bg-violet-500/10 text-sm font-semibold text-violet-300">
                AX
              </div>
            </div>
          </header>

          <div className="mx-auto max-w-7xl space-y-8 px-6 py-9 md:px-10">
            <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
              <div>
                <p className="mb-2 text-sm text-violet-400">
                  Autonomous incident intelligence
                </p>
                <h1 className="text-3xl font-semibold tracking-tight text-white">
                  Incident overview
                </h1>
                <p className="mt-2 text-sm text-slate-500">
                  Monitor incidents, investigate root causes, and manage remediation.
                </p>
              </div>
              <span className="w-fit rounded-lg border border-[#26334a] bg-[#101625] px-4 py-2 text-sm text-slate-400">
                Live monitoring · Backend integration pending
              </span>
            </div>

            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              {metrics.map((metric) => (
                <div
                  key={metric.label}
                  className="rounded-xl border border-[#222c40] bg-[#101625] p-5"
                >
                  <p className="text-sm text-slate-400">{metric.label}</p>
                  <p className="mt-4 text-3xl font-semibold text-white">
                    {metric.value}
                  </p>
                  <p className="mt-2 text-xs text-slate-500">
                    {metric.detail}
                  </p>
                </div>
              ))}
            </div>

            <section className="overflow-hidden rounded-xl border border-[#222c40] bg-[#101625]">
              <div className="flex flex-col justify-between gap-3 border-b border-[#222c40] px-6 py-5 sm:flex-row sm:items-center">
                <div>
                  <h3 className="font-semibold text-white">Recent incidents</h3>
                  <p className="mt-1 text-xs text-slate-500">
                    Incidents requiring investigation and attention
                  </p>
                </div>
                <span className="rounded-md border border-[#26334a] px-3 py-1.5 text-xs text-slate-400">
                  All incidents
                </span>
              </div>

              <div className="flex min-h-72 flex-col items-center justify-center px-6 py-12 text-center">
                <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl border border-violet-500/20 bg-violet-500/10 text-2xl text-violet-300">
                  ?
                </div>
                <h4 className="font-medium text-white">No incidents to display</h4>
                <p className="mt-2 max-w-sm text-sm leading-6 text-slate-500">
                  Incidents will appear here when they are received by AgentX.
                  Connect the dashboard to the backend to load your real data.
                </p>
              </div>
            </section>

            <footer className="flex flex-col justify-between gap-2 border-t border-[#222c40] pt-5 text-xs text-slate-600 sm:flex-row">
              <p>AgentX · AI Engineering and Incident Response</p>
              <p>Built for observable, explainable incident resolution.</p>
            </footer>
          </div>
        </section>
      </div>
    </main>
  );
}
