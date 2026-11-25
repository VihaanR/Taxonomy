import type { RunParams, RunResult } from "./types";
import sampleRun from "./mocks/sample-run.json";

export const USE_MOCK = import.meta.env.VITE_USE_MOCK === "true";
export const MOCK_RUN = sampleRun as RunResult;

export interface RunOutcome {
  run: RunResult;
  mock: boolean;
}

export class ApiError extends Error {}

/** True when the backend answers /api/health. */
export async function backendAvailable(): Promise<boolean> {
  if (USE_MOCK) return false;
  try {
    const res = await fetch("/api/health", { signal: AbortSignal.timeout(3000) });
    return res.ok;
  } catch {
    return false;
  }
}

/**
 * Upload a sample and run the pipeline. Falls back to the bundled demo run when
 * mocks are forced or the backend is unreachable; real API errors are thrown.
 */
export async function createRun(params: RunParams): Promise<RunOutcome> {
  if (USE_MOCK) return { run: MOCK_RUN, mock: true };

  const form = new FormData();
  form.append("file", params.file);
  form.append("identity", String(params.identity));
  form.append("species_identity", String(params.species_identity));
  form.append("min_abundance", String(params.min_abundance));
  if (params.sample_name) form.append("sample_name", params.sample_name);
  if (params.file_r2) form.append("file_r2", params.file_r2);
  form.append("max_ee", String(params.max_ee));
  form.append("min_length", String(params.min_length));
  if (params.forward_primer) form.append("forward_primer", params.forward_primer);
  if (params.reverse_primer) form.append("reverse_primer", params.reverse_primer);
  form.append("require_primers", String(params.require_primers));
  if (params.marker) form.append("marker", params.marker);

  let res: Response;
  try {
    res = await fetch("/api/runs", { method: "POST", body: form });
  } catch {
    return { run: MOCK_RUN, mock: true };
  }
  // Vite's dev proxy answers 5xx with an empty body when the backend is down.
  if (res.status >= 502 && res.status <= 504) return { run: MOCK_RUN, mock: true };
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (typeof body.detail === "string") detail = body.detail;
      else if (Array.isArray(body.detail)) detail = body.detail.map((d: { msg: string }) => d.msg).join("; ");
    } catch {
      /* keep the generic message */
    }
    if (res.status === 413) detail = "File is larger than the 50 MB limit.";
    throw new ApiError(detail);
  }
  return { run: (await res.json()) as RunResult, mock: false };
}

export const DEMO_FILES = ["sample_R1.fastq", "sample_R2.fastq", "sample.fastq"] as const;

/** Fetch a bundled demo FASTQ from the backend as a File, ready for upload. */
export async function fetchDemoFile(name: (typeof DEMO_FILES)[number]): Promise<File> {
  const res = await fetch(`/api/demo/${name}`);
  if (!res.ok) throw new ApiError(`Could not load demo file ${name} (${res.status}).`);
  return new File([await res.blob()], name, { type: "text/plain" });
}
