"""Copilot orchestration: retrieve -> structure -> optional LLM -> validate -> fallback."""

from __future__ import annotations

from typing import Any

from ..schemas import CopilotContext, CopilotResponse
from .deterministic import deterministic_response, evidence_payload
from .gemini import ask_gemini
from .validator import validate_response


class CopilotService:
    def __init__(self, store: Any) -> None:
        self.store = store

    def _context_row(self, context: CopilotContext):
        rows = self.store.query(
            origin=context.forecast_origin,
            commodity=context.commodity_code,
            market_level=context.market_level,
            horizon=context.horizon_days,
            province_code=context.province_code,
        )
        return None if rows.empty else rows.sort_values("projected_change_pct", ascending=False).iloc[0]

    def answer(self, message: str, context: CopilotContext) -> CopilotResponse:
        row = self._context_row(context)
        forecast_id = str(row["forecast_id"]) if row is not None else ""
        raw_evidence = self.store._evidence.get(forecast_id, {}) if forecast_id else {}
        ranking_rows = []
        if row is not None:
            ranking_rows = [
                candidate
                for candidate, _priority in self.store.alerts(
                    origin=context.forecast_origin,
                    commodity=context.commodity_code,
                    market_level=context.market_level,
                    horizon=context.horizon_days,
                )[:5]
            ]
        payload = evidence_payload(row, raw_evidence, context, alert_rows=ranking_rows)
        known_provinces = {
            str(feature.get("properties", {}).get("province_name", "")): str(feature.get("properties", {}).get("province_code", ""))
            for feature in self.store._geojson.get("features", [])
            if feature.get("properties", {}).get("province_name")
        }
        fallback = deterministic_response(
            message,
            row,
            raw_evidence,
            context,
            alert_rows=ranking_rows,
            known_provinces=known_provinces,
        )
        if not getattr(self.store, "llm_enabled", False):
            return fallback
        try:
            response = ask_gemini(message, payload)
            valid, note = validate_response(response, payload, set(known_provinces.values()))
            if valid:
                response.mode = response.mode or "Gemini structured evidence mode"
                return response
            fallback.validation_note = note
            return fallback
        except Exception as exc:  # fail closed; never expose a traceback to the user
            fallback.validation_note = f"Gemini unavailable; deterministic evidence mode used ({type(exc).__name__})."
            return fallback
