import { useEffect, useState } from "react";
import { ApiError, MOCK_RUN, USE_MOCK, backendAvailable, createRun } from "./api";
import type { RunParams, RunResult } from "./types";
import UploadForm from "./components/UploadForm";
import { DiversityCards, PipelineSummary } from "./components/RunOverview";
import OtuTable from "./components/OtuTable";
import Sunburst from "./components/Sunburst";
import Heatmap from "./components/Heatmap";
import ReportPanel from "./components/ReportPanel";

type View =
  | { kind: "idle" }
  | { kind: "running" }
  | { kind: "error"; message: string }
  | { kind: "done"; run: RunResult; mock: boolean; notice?: string };

const DEMO_VIEW: View = { kind: "done", run: MOCK_RUN, mock: true };

export default function App() {
  const [view, setView] = useState<View>(USE_MOCK ? DEMO_VIEW : { kind: "idle" });
  const [online, setOnline] = useState<boolean | null>(null);

  useEffect(() => {
    // Re-check periodically: the backend may start (or stop) after the page loads.
    const check = () => void backendAvailable().then(setOnline);
    check();
    const timer = window.setInterval(check, 15_000);
    return () => window.clearInterval(timer);
  }, []);

  async function submit(params: RunParams) {
    setView({ kind: "running" });
    try {
      const { run, mock } = await createRun(params);
      if (!USE_MOCK) setOnline(!mock);
      const notice = mock && !USE_MOCK ? "Backend unreachable. Showing demo data, not your file." : undefined;
      setView({ kind: "done", run, mock, notice });
    } catch (e) {
      setView({ kind: "error", message: e instanceof ApiError ? e.message : "Unexpected error while running the pipeline." });
    }
  }

  const mock = view.kind === "done" && view.mock;

  return (
    <div className="flex min-h-screen flex-col">
      <a href="#results" className="sr-only focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:z-50 focus:rounded-md focus:bg-white focus:px-3 focus:py-2 focus:shadow">
        Skip to results
      </a>

      <header className="border-b border-rule bg-white">
        <div className="mx-auto flex max-w-[1320px] flex-wrap items-center justify-between gap-3 px-6 py-4">
          <div>
            <h1 className="text-2xl font-bold tracking-tight">IndoBio Taxonomy Engine</h1>
            <p className="text-sm text-slate-700">eDNA metabarcoding against IndoTaxa-DB, with WPA 1972/2022 and IUCN tagging</p>
          </div>
          <div className="flex items-center gap-2 text-xs">
            {mock && (
              <span className="settle rounded-full bg-amber-100 px-2.5 py-1 font-semibold text-amber-900" role="status">
                Demo data
              </span>
            )}
            <span className="flex items-center gap-1.5 rounded-full border border-rule px-2.5 py-1 text-slate-700" role="status">
              <span aria-hidden="true" className={`h-2 w-2 rounded-full ${online ? "bg-emerald-600" : online === false ? "bg-slate-400" : "bg-slate-200"}`} />
              {online === null ? "Checking backend" : online ? "Backend online" : "Backend offline"}
            </span>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-[1320px] flex-1 space-y-6 px-6 py-6">
        <UploadForm
          busy={view.kind === "running"}
          onSubmit={submit}
          onDemo={() => setView(DEMO_VIEW)}
        />

        <div id="results" tabIndex={-1} className="space-y-6 outline-none">
          {view.kind === "idle" && (
            <p className="text-sm text-slate-700">Upload a FASTA or FASTQ file, or choose “Run demo sample” to run the bundled paired-end demo files.</p>
          )}
          {view.kind === "running" && <ResultsSkeleton />}
          {view.kind === "error" && (
            <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-900">
              {view.message}
            </div>
          )}
          {view.kind === "done" && <Results key={view.run.id} run={view.run} notice={view.notice} />}
        </div>
      </main>

      <footer className="border-t border-rule bg-white">
        <div className="mx-auto flex max-w-[1320px] flex-wrap justify-between gap-2 px-6 py-4 text-xs text-slate-700">
          <p>Prototype for Smart India Hackathon problem statement SIH25042 (MoES / CMLRE). Not an official Government of India service.</p>
          <p>Reference sequences: NCBI GenBank. Conservation status: WPA 1972 (2022 amendment), IUCN Red List.</p>
        </div>
      </footer>
    </div>
  );
}

function Results({ run, notice }: { run: RunResult; notice?: string }) {
  if (run.status === "failed")
    return (
      <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-900">
        Pipeline failed: {run.error ?? "unknown error"}
      </div>
    );
  if (!run.stats || !run.diversity) return null;

  return (
    <>
      {notice && (
        <div role="status" className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
          {notice}
        </div>
      )}
      <div className="enter flex flex-wrap items-baseline justify-between gap-2" style={{ "--i": 0 } as React.CSSProperties}>
        <h2 className="text-xl font-semibold">{run.sample_name ?? "Unnamed sample"}</h2>
        <span className="font-mono text-xs text-slate-600">
          {run.id} · {new Date(run.created_at).toLocaleString("en-IN")}
        </span>
      </div>
      <PipelineSummary stats={run.stats} />
      <DiversityCards diversity={run.diversity} />
      <div className="grid items-start gap-6 lg:grid-cols-2">
        <Sunburst otus={run.otus} />
        <Heatmap otus={run.otus} />
      </div>
      {run.report && <ReportPanel report={run.report} />}
      <OtuTable otus={run.otus} />
    </>
  );
}

function ResultsSkeleton() {
  return (
    <div aria-busy="true" className="space-y-6">
      <p role="status" className="text-sm text-slate-700">Filtering, dereplicating, clustering and annotating reads. Large files can take a minute.</p>
      <div className="skeleton h-24" />
      <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
        {Array.from({ length: 5 }, (_, i) => (
          <div key={i} className="skeleton h-28" />
        ))}
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="skeleton h-96" />
        <div className="skeleton h-96" />
      </div>
    </div>
  );
}
