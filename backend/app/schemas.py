"""API contract for the IndoBio Taxonomy Engine.

Every component (pipeline, API, frontend mocks) builds against these models.
Change them only deliberately: the frontend mock `frontend/src/mocks/sample-run.json`
and `docs/api-contract.md` must be updated in the same change.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class WPASchedule(str, Enum):
    """Indian Wildlife Protection Act 1972 (2022 Amendment) schedules."""

    I = "I"
    II = "II"
    III = "III"
    IV = "IV"
    NONE = "none"


class IUCNStatus(str, Enum):
    CR = "CR"
    EN = "EN"
    VU = "VU"
    NT = "NT"
    LC = "LC"
    DD = "DD"
    NE = "NE"  # not evaluated


class Bioindicator(str, Enum):
    CLEAN_WATER = "clean_water"  # e.g. oligotrophic diatoms
    EUTROPHIC = "eutrophic"  # e.g. bloom-forming cyanobacteria
    NONE = "none"


class ClusterEngine(str, Enum):
    VSEARCH = "vsearch"
    PYTHON = "python"  # deterministic offline fallback


class RunStatus(str, Enum):
    COMPLETED = "completed"
    FAILED = "failed"


class RunRequest(BaseModel):
    """Parameters sent alongside the uploaded FASTA/FASTQ file (multipart form fields)."""

    identity: float = Field(0.97, ge=0.80, le=1.0, description="OTU clustering identity threshold")
    marker: str | None = Field(
        None,
        pattern=r"^(MiFish|12S|COI|16S|rbcL|cytb)$",
        description="Region the primers amplify: 'MiFish' = the MiFish-U 12S amplicon; only references for it are used. None = all",
    )
    species_identity: float | None = Field(
        None,
        ge=0.95,
        le=1.0,
        description="Minimum reference identity to name a species (and attach WPA/IUCN tags). "
        "None = per-marker default (MiFish 0.985, COI 0.97)",
    )
    min_abundance: int = Field(1, ge=1, description="Drop dereplicated sequences below this read count")
    sample_name: str | None = Field(None, max_length=120)
    # Read clean-up (applied before dereplication).
    max_ee: float | None = Field(1.0, ge=0.0, description="Max expected errors per FASTQ read; None disables")
    min_length: int = Field(50, ge=1, description="Discard reads shorter than this after trimming")
    forward_primer: str | None = Field(None, max_length=60, pattern=r"^[ACGTURYSWKMBDHVNIacgturyswkmbdhvni]*$")
    reverse_primer: str | None = Field(None, max_length=60, pattern=r"^[ACGTURYSWKMBDHVNIacgturyswkmbdhvni]*$")
    require_primers: bool = Field(False, description="Discard reads where the forward primer is not found on either strand")


class TaxonHit(BaseModel):
    """Best IndoTaxa-DB match for an OTU. `taxon` is None when unassigned."""

    taxon: str | None = Field(None, description="Name at `rank`, e.g. 'Platanista gangetica' or 'Platanista'")
    rank: str | None = Field(
        None, description="'species', 'genus', 'family' or 'order'; legal/ecological tags are set only for 'species'"
    )
    closest_species: str | None = Field(None, description="Best-matching reference species, whatever the rank")
    closest_protected: bool = Field(
        False, description="closest_species is WPA Sch. I/II or IUCN CR/EN/VU (flag for confirmation when rank != species)"
    )
    common_name: str | None = None
    group: str | None = Field(None, description="Coarse group: mammal, fish, reptile, diatom, cyanobacteria, ...")
    lineage: list[str] = Field(default_factory=list, description="Rank-ordered lineage, kingdom -> species")
    identity: float = Field(..., ge=0.0, le=1.0, description="Global identity of OTU centroid vs reference")
    reference_id: str | None = Field(None, description="NCBI accession or BOLD process ID of the matched reference")
    region: str | None = Field(None, description="Endemic type-locality region if matched in pass 2")
    endemic: bool = False
    wpa_schedule: WPASchedule = WPASchedule.NONE
    iucn: IUCNStatus = IUCNStatus.NE
    bioindicator: Bioindicator = Bioindicator.NONE
    status_verified: bool = Field(True, description="False when the WPA/IUCN values for this taxon are not yet expert-verified")


class OTU(BaseModel):
    id: str = Field(..., description="Stable ID, e.g. 'OTU_1' ordered by descending abundance")
    centroid: str = Field(..., description="Centroid nucleotide sequence")
    abundance: int = Field(..., ge=1, description="Total reads in the cluster")
    relative_abundance: float = Field(..., ge=0.0, le=1.0)
    size: int = Field(..., ge=1, description="Number of unique (dereplicated) sequences in the cluster")
    hit: TaxonHit


class DiversityMetrics(BaseModel):
    observed: int = Field(..., ge=0, description="Observed OTU richness S_obs")
    shannon: float = Field(..., description="Shannon-Wiener H' = -sum p_i ln p_i")
    simpson: float = Field(..., description="Simpson 1 - D = 1 - sum p_i^2")
    chao1: float | None = Field(
        None,
        description="bias-corrected S_obs + F1(F1-1) / (2(F2+1)). "
        "None when min_abundance > 1 removed the singletons Chao1 needs",
    )
    pielou: float | None = Field(None, description="J' = H' / ln S; None when S <= 1")


class PreprocessStats(BaseModel):
    """What read clean-up did. Counts are reads (pairs when `paired`)."""

    input_reads: int
    paired: bool = False
    merged_pairs: int = 0
    unmerged_pairs: int = 0
    primers_trimmed: int = 0
    reoriented: int = 0
    primer_missing_discarded: int = 0
    quality_discarded: int = 0
    length_discarded: int = 0
    passed: int
    notes: list[str] = Field(default_factory=list)


class PipelineStats(BaseModel):
    total_reads: int = Field(..., description="Reads (or read pairs) in the upload, before clean-up")
    unique_sequences: int
    otus: int
    assigned_otus: int
    engine: ClusterEngine
    identity: float
    duration_ms: int
    preprocessing: PreprocessStats | None = None
    marker: str | None = Field(None, description="Marker region matched against (None = all)")
    undetectable_taxa: list[str] = Field(
        default_factory=list,
        description="Curated taxa with no reference sequence for this marker: absent from results by construction, not by biology",
    )


class Report(BaseModel):
    """Ecological synthesis. Always produced from a template; optionally rewritten by an LLM."""

    summary: str
    protected_species: list[str] = Field(default_factory=list, description="WPA Schedule I/II taxa detected")
    threatened_species: list[str] = Field(default_factory=list, description="IUCN CR/EN/VU taxa detected")
    possible_protected: list[str] = Field(
        default_factory=list,
        description="Genus/family/order-level matches whose closest reference species is protected or threatened; "
        "needs confirmation (e.g. longer marker or second marker)",
    )
    water_quality: str = Field(..., description="Bioindicator-based water quality statement")
    alerts: list[str] = Field(default_factory=list)
    generated_by: str = Field("template", description="'template' or the LLM model id")


class RunResult(BaseModel):
    id: str
    sample_name: str | None = None
    status: RunStatus
    created_at: datetime
    error: str | None = None
    stats: PipelineStats | None = None
    otus: list[OTU] = Field(default_factory=list)
    diversity: DiversityMetrics | None = None
    report: Report | None = None


class ReferenceTaxon(BaseModel):
    """One row of data/taxa.csv joined with its fetched reference sequences."""

    scientific_name: str
    common_name: str | None = None
    group: str
    markers: list[str] = Field(default_factory=list, description="Marker regions curated for this taxon, e.g. ['12S', 'COI']")
    wpa_schedule: WPASchedule
    iucn: IUCNStatus
    endemic_region: str | None = None
    bioindicator: Bioindicator = Bioindicator.NONE
    reference_ids: list[str] = Field(default_factory=list)
    status_verified: bool = Field(True, description="False when the WPA/IUCN values are not yet expert-verified")


class Health(BaseModel):
    status: str = "ok"
    vsearch_available: bool
    demo_mode: str = Field(..., description="'offline' or 'online'")
    reference_taxa: int
