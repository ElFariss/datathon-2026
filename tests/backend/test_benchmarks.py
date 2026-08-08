from app.backend.services.benchmarks import load_benchmarks


def test_benchmarks_keep_diagnostic_blend_out_of_headline() -> None:
    rows = load_benchmarks()
    assert rows
    diagnostic = [row for row in rows if "INVERSE_MAE_BLEND" in row["model"]]
    assert diagnostic
    assert all(not row["headline_eligible"] for row in diagnostic)
