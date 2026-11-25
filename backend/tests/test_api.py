from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import app.main as main_module
from app.main import app
from app.schemas import RunResult, RunStatus
from sequences import PLATANISTA, PLATANISTA_1MM


@pytest.fixture
def client(fixture_data_dir, monkeypatch) -> TestClient:
    monkeypatch.setenv("INDOBIO_DATA_DIR", str(fixture_data_dir))
    monkeypatch.setenv("DEMO_MODE", "offline")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    return TestClient(app)


@pytest.fixture
def fastq_bytes() -> bytes:
    records = [PLATANISTA, PLATANISTA_1MM]
    lines: list[str] = []
    for index, sequence in enumerate(records, start=1):
        lines.extend([f"@read{index}", sequence, "+", "I" * len(sequence)])
    return ("\n".join(lines) + "\n").encode("ascii")


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["demo_mode"] == "offline"
    assert body["reference_taxa"] == 5


def test_create_run_returns_run_result(client, fastq_bytes):
    response = client.post(
        "/api/runs",
        data={"identity": "0.97", "min_abundance": "1", "sample_name": "Siang river", "min_length": "20"},
        files={"file": ("sample.fastq", fastq_bytes, "text/plain")},
    )
    assert response.status_code == 201, response.text

    result = RunResult.model_validate(response.json())
    assert result.status is RunStatus.COMPLETED
    assert result.sample_name == "Siang river"
    assert result.error is None
    assert result.stats is not None
    assert result.stats.otus == 1
    assert result.stats.total_reads == 2
    assert result.stats.assigned_otus == 1
    assert result.otus[0].hit.taxon == "Platanista gangetica"
    assert result.otus[0].abundance == 2
    assert result.report is not None

    fetched = client.get(f"/api/runs/{result.id}")
    assert fetched.status_code == 200
    assert RunResult.model_validate(fetched.json()).otus[0].id == "OTU_1"

    listing = client.get("/api/runs")
    assert listing.status_code == 200
    assert isinstance(listing.json(), list)
    assert all(item["otus"] == [] for item in listing.json())


def test_missing_run_is_404(client):
    assert client.get("/api/runs/does-not-exist").status_code == 404


def test_empty_upload_is_400(client):
    response = client.post("/api/runs", files={"file": ("empty.fasta", b"", "text/plain")})
    assert response.status_code == 400


def test_wrong_format_is_400(client):
    response = client.post(
        "/api/runs", files={"file": ("junk.txt", b"hello world\n", "text/plain")}
    )
    assert response.status_code == 400


def test_invalid_form_field_is_422(client, fastq_bytes):
    response = client.post(
        "/api/runs",
        data={"identity": "0.10"},
        files={"file": ("sample.fastq", fastq_bytes, "text/plain")},
    )
    assert response.status_code == 422


def test_upload_over_cap_is_413(client, fastq_bytes, monkeypatch):
    monkeypatch.setattr(main_module, "MAX_UPLOAD_BYTES", 10)
    response = client.post(
        "/api/runs", files={"file": ("sample.fastq", fastq_bytes, "text/plain")}
    )
    assert response.status_code == 413


def test_reference_taxa(client):
    response = client.get("/api/reference/taxa")
    assert response.status_code == 200
    taxa = response.json()
    assert len(taxa) == 5
    dolphin = next(item for item in taxa if item["scientific_name"] == "Platanista gangetica")
    assert dolphin["wpa_schedule"] == "I"
    assert dolphin["endemic_region"] == "River Ganga"


def test_demo_files_are_served_from_allowlist_only(client, tmp_path, monkeypatch):
    demo = tmp_path / "demo"
    demo.mkdir()
    (demo / "sample_R1.fastq").write_text("@r\nACGT\n+\nIIII\n")
    monkeypatch.setenv("INDOBIO_DATA_DIR", str(tmp_path))
    ok = client.get("/api/demo/sample_R1.fastq")
    assert ok.status_code == 200 and ok.text.startswith("@r")
    assert client.get("/api/demo/taxa.csv").status_code == 404
    assert client.get("/api/demo/..%2Ftaxa.csv").status_code == 404
