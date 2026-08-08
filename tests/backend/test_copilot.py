from app.backend.reasoning.deterministic import deterministic_response, evidence_payload
from app.backend.reasoning.validator import validate_response
from app.backend.schemas import CopilotContext
from app.backend.services.artifacts import ForecastStore


def test_deterministic_copilot_is_grounded_and_target_free() -> None:
    store = ForecastStore()
    row = store.query(origin="2026-07-17", commodity="CRM", market_level="retail", horizon=7).iloc[0]
    raw = store._evidence[row["forecast_id"]]
    context = CopilotContext(province_code=row["province_code"], commodity_code="CRM", market_level="retail", horizon_days=7, forecast_origin="2026-07-17")
    payload = evidence_payload(row, raw, context)
    serialized = str(payload)
    assert "target_price" not in serialized
    response = deterministic_response("Why is this province elevated?", row, raw, context)
    valid, note = validate_response(response, payload)
    assert valid, note
    assert response.mode == "Deterministic evidence mode"
    assert all(action.action_id in {"VERIFY_MARKET_PRICE", "ESCALATE_HUMAN_REVIEW", "ABSTAIN"} for action in response.actions)


def test_validator_rejects_unknown_number_and_evidence() -> None:
    store = ForecastStore()
    row = store.query(origin="2026-07-17", commodity="CRM", market_level="retail", horizon=7).iloc[0]
    raw = store._evidence[row["forecast_id"]]
    context = CopilotContext(province_code=row["province_code"], commodity_code="CRM", market_level="retail", horizon_days=7, forecast_origin="2026-07-17")
    payload = evidence_payload(row, raw, context)
    response = deterministic_response("Why?", row, raw, context)
    response.summary = "The verified price is 999999 IDR."
    valid, note = validate_response(response, payload)
    assert not valid
    assert "number" in (note or "")
    response = deterministic_response("Why?", row, raw, context)
    response.reasons[0].evidence_ids = ["EV-NOT-REAL"]
    valid, note = validate_response(response, payload)
    assert not valid
    assert "evidence ID" in (note or "")
