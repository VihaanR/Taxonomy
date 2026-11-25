// Mirrors backend/app/schemas.py — keep in sync (see docs/api-contract.md).

export type WPASchedule = "I" | "II" | "III" | "IV" | "none";
export type IUCNStatus = "CR" | "EN" | "VU" | "NT" | "LC" | "DD" | "NE";
export type Bioindicator = "clean_water" | "eutrophic" | "none";
export type ClusterEngine = "vsearch" | "python";
export type RunStatus = "completed" | "failed";

export type TaxonRank = "species" | "genus" | "family" | "order";

export interface TaxonHit {
  taxon: string | null;
  rank?: TaxonRank | null;
  closest_species?: string | null;
  closest_protected?: boolean;
  common_name: string | null;
  group: string | null;
  lineage: string[];
  identity: number;
  reference_id: string | null;
  region: string | null;
  endemic: boolean;
  wpa_schedule: WPASchedule;
  iucn: IUCNStatus;
  bioindicator: Bioindicator;
  status_verified?: boolean;
}

export interface OTU {
  id: string;
  centroid: string;
  abundance: number;
  relative_abundance: number;
  size: number;
  hit: TaxonHit;
}

export interface DiversityMetrics {
  observed: number;
  shannon: number;
  simpson: number;
  chao1: number | null;
  pielou: number | null;
}

export interface PreprocessStats {
  input_reads: number;
  paired: boolean;
  merged_pairs: number;
  unmerged_pairs: number;
  primers_trimmed: number;
  reoriented: number;
  primer_missing_discarded: number;
  quality_discarded: number;
  length_discarded: number;
  passed: number;
  notes: string[];
}

export interface PipelineStats {
  total_reads: number;
  unique_sequences: number;
  otus: number;
  assigned_otus: number;
  engine: ClusterEngine;
  identity: number;
  duration_ms: number;
  preprocessing?: PreprocessStats | null;
  marker?: string | null;
  undetectable_taxa?: string[];
}

export interface Report {
  summary: string;
  protected_species: string[];
  threatened_species: string[];
  possible_protected?: string[];
  water_quality: string;
  alerts: string[];
  generated_by: string;
}

export interface RunResult {
  id: string;
  sample_name: string | null;
  status: RunStatus;
  created_at: string;
  error: string | null;
  stats: PipelineStats | null;
  otus: OTU[];
  diversity: DiversityMetrics | null;
  report: Report | null;
}

export interface RunParams {
  file: File;
  file_r2?: File;
  identity: number;
  species_identity: number;
  min_abundance: number;
  sample_name?: string;
  max_ee: number;
  min_length: number;
  forward_primer?: string;
  reverse_primer?: string;
  require_primers: boolean;
  marker?: string;
}
