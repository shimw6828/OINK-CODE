import csv
from io import BytesIO, StringIO

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_only_reports_api_process() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "oink-api"}


def test_old_versioned_path_is_not_registered() -> None:
    assert client.get("/api/v1/health").status_code == 404


def test_inspect_fasta_returns_sequence_summary() -> None:
    response = client.post("/api/sequences/inspect", json={"fasta": ">example\nACGTN\nAC"})
    assert response.status_code == 200
    assert response.json() == {
        "length_bp": 7,
        "base_counts": {"A": 2, "C": 2, "G": 1, "T": 1, "N": 1},
        "gc_percent": 42.86,
        "matches_model_window": False,
    }


def test_inspect_rejects_multiple_records_and_invalid_bases() -> None:
    for fasta in (">one\nACGT\n>two\nACGT", "ACGX"):
        response = client.post("/api/sequences/inspect", json={"fasta": fasta})
        assert response.status_code == 422


def test_model_window_indicator() -> None:
    response = client.post("/api/sequences/inspect", json={"fasta": "A" * 32_768})
    assert response.status_code == 200
    assert response.json()["matches_model_window"] is True


def test_vite_origin_is_allowed() -> None:
    response = client.options(
        "/api/sequences/inspect",
        headers={
            "Origin": "http://127.0.0.1:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:5173"


def test_precomputed_example_tracks() -> None:
    response = client.get("/api/sequences/example-tracks")
    assert response.status_code == 200
    data = response.json()
    assert data["sequence_id"] == "example"
    assert data["num_tracks"] == 58
    assert data["num_bins"] == 3125
    assert data["bin_size_bp"] is None
    assert len(data["tracks"]) == 58
    assert [track["index"] for track in data["tracks"]] == list(range(58))
    assert data["tracks"][3]["name"] == "RNA-seq-minus_LW_Cerebellum"
    assert data["tracks"][4]["name"] == "RNA-seq-plus_LW_Cerebellum"
    assert all(len(track["values"]) == 3125 for track in data["tracks"])


def test_track_count_is_read_from_file(tmp_path, monkeypatch) -> None:
    import numpy as np

    from app.services import sequences

    path = tmp_path / "another_predictions.npy"
    np.save(path, np.array([[1, 2, 3], [4, 5, 6]], dtype=np.float32))
    monkeypatch.setattr(sequences, "track_file", lambda: path)

    result = sequences.load_example_tracks()
    assert result.num_bins == 2
    assert result.num_tracks == 3
    assert [track.values for track in result.tracks] == [[1.0, 4.0], [2.0, 5.0], [3.0, 6.0]]


def test_demo_job_waits_then_returns_example_result(monkeypatch) -> None:
    from app.services import jobs

    submitted = client.post("/api/jobs", json={"fasta": ">example\nACGT"})
    assert submitted.status_code == 202
    job_id = submitted.json()["job_id"]
    assert submitted.json()["status"] == "running"
    assert client.get(f"/api/jobs/{job_id}/result").status_code == 409
    assert client.get(f"/api/jobs/{job_id}/download").status_code == 409

    started_at = jobs._jobs[job_id].started_at
    monkeypatch.setattr(jobs, "monotonic", lambda: started_at + 5.1)
    status = client.get(f"/api/jobs/{job_id}")
    assert status.json()["status"] == "completed"
    result = client.get(f"/api/jobs/{job_id}/result")
    assert result.status_code == 200
    assert result.json()["result_kind"] == "all_tracks"
    assert result.json()["matches_submitted_sequence"] is False
    assert result.json()["prediction"]["num_tracks"] == 58
    download = client.get(f"/api/jobs/{job_id}/download")
    assert download.status_code == 200
    assert "attachment" in download.headers["content-disposition"]
    rows = list(csv.reader(StringIO(download.text)))
    assert rows[0] == ["bin_index", *(
        f"track_{track['index'] + 1}__{track['name']}" for track in result.json()["prediction"]["tracks"]
    )]
    assert len(rows) == 3126
    assert rows[1][0] == "0"
    assert float(rows[1][1]) == result.json()["prediction"]["tracks"][0]["values"][0]


def test_demo_job_rejects_invalid_sequence() -> None:
    response = client.post("/api/jobs", json={"fasta": "ACGTX"})
    assert response.status_code == 422


def test_track_job_returns_only_requested_samples(monkeypatch) -> None:
    from app.services import jobs

    names = ["H3K27ac_LW_Liver", "RNA-seq-plus_LW_Fat"]
    submitted = client.post(
        "/api/jobs/track",
        data={"samples": names},
        files={"file": ("input.fa", b">input\n" + b"A" * 32769, "text/plain")},
    )
    assert submitted.status_code == 202
    job_id = submitted.json()["job_id"]
    assert client.get(f"/api/jobs/{job_id}/result").status_code == 409
    started_at = jobs._jobs[job_id].started_at
    monkeypatch.setattr(jobs, "monotonic", lambda: started_at + 5.1)
    result = client.get(f"/api/jobs/{job_id}/result")
    assert result.status_code == 200
    assert result.json()["result_kind"] == "selected_tracks"
    prediction = result.json()["prediction"]
    assert prediction["num_tracks"] == 2
    assert [track["name"] for track in prediction["tracks"]] == names
    assert [track["index"] for track in prediction["tracks"]] == [31, 14]
    download = client.get(f"/api/jobs/{job_id}/download")
    assert next(csv.reader(StringIO(download.text))) == ["bin_index", "track_32__H3K27ac_LW_Liver", "track_15__RNA-seq-plus_LW_Fat"]


def test_track_job_rejects_unknown_sample() -> None:
    response = client.post(
        "/api/jobs/track",
        data={"samples": "unknown"},
        files={"file": ("input.fa", b">input\n" + b"A" * 32769, "text/plain")},
    )
    assert response.status_code == 422


def test_hic_job_returns_selected_tissue_matrices(monkeypatch) -> None:
    import numpy as np

    from app.services import jobs

    tissues = ["Intestine", "Cerebellum"]
    submitted = client.post(
        "/api/jobs/3d",
        data={"tissues": tissues},
        files={"file": ("input.fa", b">input\n" + b"A" * 32769, "text/plain")},
    )
    assert submitted.status_code == 202
    job_id = submitted.json()["job_id"]
    assert client.get(f"/api/jobs/{job_id}/result").status_code == 409
    assert client.get(f"/api/jobs/{job_id}/heatmap/Intestine").status_code == 409

    started_at = jobs._jobs[job_id].started_at
    monkeypatch.setattr(jobs, "monotonic", lambda: started_at + 5.1)
    result = client.get(f"/api/jobs/{job_id}/result")
    assert result.status_code == 200
    data = result.json()
    assert data["result_kind"] == "selected_hic"
    assert data["prediction"] is None
    assert [item["tissue"] for item in data["heatmaps"]] == tissues
    assert all(item["size"] == 512 for item in data["heatmaps"])

    example = np.load("example/all_tissues.npy", mmap_mode="r")
    matrix = client.get(data["heatmaps"][0]["data_url"])
    assert matrix.status_code == 200
    actual = np.frombuffer(matrix.content, dtype="<f4").reshape((512, 512))
    np.testing.assert_array_equal(actual, example[:, :, 4])
    assert client.get(f"/api/jobs/{job_id}/heatmap/Liver").status_code == 404

    download = client.get(f"/api/jobs/{job_id}/download")
    assert download.status_code == 200
    assert download.headers["content-disposition"].endswith('.npz"')
    with np.load(BytesIO(download.content)) as archive:
        assert archive.files == tissues
        np.testing.assert_array_equal(archive["Cerebellum"], example[:, :, 0])


def test_hic_job_rejects_unknown_tissue() -> None:
    response = client.post(
        "/api/jobs/3d",
        data={"tissues": "Unknown"},
        files={"file": ("input.fa", b">input\n" + b"A" * 32769, "text/plain")},
    )
    assert response.status_code == 422
