"""FastAPI application implementing docs/api-contract.md.

Runs are processed synchronously and held in memory. Uploads are written to a
temporary directory outside the repo under a fixed name; the client-supplied
filename is never used as a path.
"""

from __future__ import annotations

import os
import tempfile
import uuid
from collections import OrderedDict
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool

from app.schemas import Health, ReferenceTaxon, RunRequest, RunResult, RunStatus
from pipeline import ParseError, run_pipeline
from pipeline.cluster import vsearch_available
from pipeline.reference import cached_reference

MAX_UPLOAD_BYTES = 50 * 1024 * 1024
_CHUNK = 1024 * 1024

app = FastAPI(
    title="IndoBio Taxonomy Engine",
    version="1.0.0",
    docs_url="/api/docs",  # under /api so the Vercel rewrite reaches it
    openapi_url="/api/openapi.json",
    redoc_url=None,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MAX_STORED_RUNS = 50  # in-memory store: oldest runs are evicted first
_runs: OrderedDict[str, RunResult] = OrderedDict()


def get_data_dir() -> Path:
    """Repo ``data/`` by default, overridable with INDOBIO_DATA_DIR."""
    override = os.environ.get("INDOBIO_DATA_DIR")
    if override:
        return Path(override).expanduser()
    return Path(__file__).resolve().parents[2] / "data"


def demo_mode() -> str:
    return "offline" if os.environ.get("DEMO_MODE", "").strip().lower() == "offline" else "online"


@app.get("/api/health", response_model=Health)
def health() -> Health:
    return Health(
        status="ok",
        vsearch_available=vsearch_available(),
        demo_mode=demo_mode(),
        reference_taxa=len(cached_reference(get_data_dir()).taxa),
    )


async def _read_upload(upload: UploadFile) -> bytes:
    chunks: list[bytes] = []
    size = 0
    while chunk := await upload.read(_CHUNK):
        size += len(chunk)
        if size > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="file exceeds the 50 MB limit")
        chunks.append(chunk)
    payload = b"".join(chunks)
    if not payload.strip():
        raise HTTPException(status_code=400, detail="uploaded file is empty")
    return payload


@app.post("/api/runs", response_model=RunResult, status_code=201)
async def create_run(
    file: UploadFile = File(...),
    file_r2: UploadFile | None = File(None),
    identity: float = Form(0.97, ge=0.80, le=1.0),
    species_identity: float | None = Form(None, ge=0.95, le=1.0),
    marker: str | None = Form(None),
    min_abundance: int = Form(1, ge=1),
    sample_name: str | None = Form(None, max_length=120),
    max_ee: float | None = Form(1.0, ge=0.0),
    min_length: int = Form(50, ge=1),
    forward_primer: str | None = Form(None),
    reverse_primer: str | None = Form(None),
    require_primers: bool = Form(False),
) -> RunResult:
    try:
        run_request = RunRequest(
            identity=identity,
            species_identity=species_identity,
            marker=marker or None,
            min_abundance=min_abundance,
            sample_name=sample_name,
            max_ee=max_ee,
            min_length=min_length,
            forward_primer=forward_primer or None,
            reverse_primer=reverse_primer or None,
            require_primers=require_primers,
        )
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors(include_url=False, include_context=False)) from exc

    payload = await _read_upload(file)
    mate_payload = await _read_upload(file_r2) if file_r2 is not None else None

    run_id = uuid.uuid4().hex
    created_at = datetime.now(timezone.utc)
    with tempfile.TemporaryDirectory(prefix="indobio-upload-") as tmp:
        upload_path = Path(tmp) / "upload"  # fixed name: never trust the client filename
        upload_path.write_bytes(payload)
        mate_path = None
        if mate_payload is not None:
            mate_path = Path(tmp) / "upload_r2"
            mate_path.write_bytes(mate_payload)
        try:
            result = await run_in_threadpool(
                run_pipeline, upload_path, run_request, get_data_dir(), mate_path
            )
        except ParseError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:  # pipeline failure after parsing
            result = RunResult(
                id=run_id,
                sample_name=run_request.sample_name,
                status=RunStatus.FAILED,
                created_at=created_at,
                error=str(exc) or exc.__class__.__name__,
            )

    stored = result.model_copy(update={"id": run_id, "created_at": created_at})
    _runs[run_id] = stored
    while len(_runs) > MAX_STORED_RUNS:
        _runs.popitem(last=False)
    return stored


@app.get("/api/runs/{run_id}", response_model=RunResult)
def get_run(run_id: str) -> RunResult:
    result = _runs.get(run_id)
    if result is None:
        raise HTTPException(status_code=404, detail="run not found")
    return result


@app.get("/api/runs", response_model=list[RunResult])
def list_runs() -> list[RunResult]:
    newest_first = sorted(_runs.values(), key=lambda run: run.created_at, reverse=True)
    return [run.model_copy(update={"otus": []}) for run in newest_first]


@app.get("/api/reference/taxa", response_model=list[ReferenceTaxon])
def reference_taxa() -> list[ReferenceTaxon]:
    return cached_reference(get_data_dir()).taxon_list()


# Fixed allowlist: the name in the URL is only ever a dict key, never a path.
DEMO_FILES = {
    "sample.fastq": "sample.fastq",
    "sample_R1.fastq": "sample_R1.fastq",
    "sample_R2.fastq": "sample_R2.fastq",
}


@app.get("/api/demo/{name}")
def demo_file(name: str) -> FileResponse:
    """Serve the bundled synthetic demo FASTQ files (see scripts/make_demo_sample.py)."""
    filename = DEMO_FILES.get(name)
    path = get_data_dir() / "demo" / filename if filename else None
    if path is None or not path.is_file():
        raise HTTPException(status_code=404, detail="demo file not found")
    return FileResponse(path, media_type="text/plain", filename=filename)
