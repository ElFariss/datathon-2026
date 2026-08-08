"""Deterministic, evidence-grounded Copilot fallback and prompt context."""

from __future__ import annotations

import re
from typing import Any

import pandas as pd

from ..rules import warning_rank
from ..schemas import (
    AnalystAction,
    CopilotContext,
    CopilotResponse,
    CopilotReason,
    DashboardAction,
)


COMMODITY_ALIASES = {
    "bawang merah": "BM",
    "shallot": "BM",
    "onion": "BM",
    "cabai merah keriting": "CMK",
    "red curly chili": "CMK",
    "curly chili": "CMK",
    "cabai rawit": "CRM",
    "cabai rawit merah": "CRM",
    "bird eye chili": "CRM",
}
MARKET_ALIASES = {"retail": "retail", "eceran": "retail", "wholesale": "wholesale", "grosir": "wholesale", "producer": "producer", "produsen": "producer"}


def _display_idr(value: float) -> str:
    return f"Rp{value:,.0f}/kg".replace(",", ".")


def _display_pct(value: float) -> str:
    return f"{value:+.1f}%"


def evidence_payload(row: pd.Series | None, evidence: dict[str, Any], context: CopilotContext) -> dict[str, Any]:
    """Build the exact structured payload sent to the optional LLM.

    The target/realized price is intentionally absent. This object is also the
    deterministic Copilot's complete source of truth.
    """

    forecast: dict[str, Any] = {}
    if row is not None:
        forecast = {
            "forecast_id": str(row["forecast_id"]),
            "province_code": str(row["province_code"]),
            "province_name": str(row["province_name"]),
            "commodity_code": str(row["commodity_code"]),
            "commodity_name": str(row["commodity_name"]),
            "market_level": str(row["market_level"]),
            "forecast_origin": str(row["forecast_origin"]),
            "target_date": str(row["target_date"]),
            "horizon_days": int(row["horizon_days"]),
            "current_price": float(row["current_price"]),
            "predicted_price": float(row["predicted_price"]),
            "projected_change": float(row["projected_change"]),
            "projected_change_pct": float(row["projected_change_pct"]),
            "warning_level": str(row["warning_level"]),
            "model": str(row["model"]),
            "model_version": str(row.get("model_version", "")),
            "data_version": str(row.get("data_version", "")),
            "unsupported_outputs": [
                "shock_probability",
                "propagation_probability",
                "SHAP / TimeSHAP / GNN explanations",
                "uncertainty intervals",
            ],
        }
    safe_evidence = {
        "evidence_quality_score": evidence.get("evidence_quality_score"),
        "items": evidence.get("items", []),
        "attribution_available": bool(evidence.get("attribution_available", False)),
        "attribution_note": evidence.get("attribution_note", "Model attribution is not available for this snapshot."),
        "abstention_required": bool(evidence.get("abstention_required", False)),
    }
    return {
        "context": context.model_dump() if hasattr(context, "model_dump") else context.dict(),
        "forecast": forecast,
        "evidence_quality": safe_evidence,
        "modalities": safe_evidence["items"],
        "dominant_evidence": [],
        "graph_paths": [],
        "abstention": {"required": safe_evidence["abstention_required"], "reason": ""},
    }


def parse_dashboard_actions(message: str, context: CopilotContext, known_provinces: dict[str, str]) -> list[DashboardAction]:
    lower = message.lower()
    actions: list[DashboardAction] = []
    for alias, code in COMMODITY_ALIASES.items():
        if alias in lower:
            actions.append(DashboardAction(type="SET_COMMODITY", value=code))
            break
    for alias, level in MARKET_ALIASES.items():
        if alias in lower:
            actions.append(DashboardAction(type="SET_MARKET_LEVEL", value=level))
            break
    horizon_match = re.search(r"\b(7|14)\s*(?:day|hari|d)\b", lower)
    if horizon_match:
        actions.append(DashboardAction(type="SET_HORIZON", value=int(horizon_match.group(1))))
    if any(term in lower for term in ["most dangerous", "highest risk", "top alerts", "paling berisiko", "tertinggi"]):
        actions.extend([
            DashboardAction(type="SET_MAP_LAYER", value="risk"),
            DashboardAction(type="FILTER_RISK", value=["HIGH", "ELEVATED"]),
        ])
    requested_codes = [code for name, code in known_provinces.items() if name.lower() in lower]
    if "compare" in lower or "bandingkan" in lower:
        values = list(dict.fromkeys(([context.province_code] if context.province_code else []) + requested_codes))
        if len(values) >= 2:
            actions.append(DashboardAction(type="COMPARE_PROVINCES", value=values[:4]))
    return actions


def deterministic_response(
    message: str,
    row: pd.Series | None,
    evidence: dict[str, Any],
    context: CopilotContext,
    alert_rows: list[pd.Series] | None = None,
    known_provinces: dict[str, str] | None = None,
) -> CopilotResponse:
    """Answer only from the supplied forecast/evidence rows."""

    known_provinces = known_provinces or {}
    dashboard_actions = parse_dashboard_actions(message, context, known_provinces)
    if row is None:
        return CopilotResponse(
            summary="I cannot provide a verified answer for this request using the currently loaded PasarPulse evidence.",
            reasons=[CopilotReason(text="No matching forecast snapshot is loaded.", evidence_ids=[])],
            actions=[AnalystAction(action_id="ABSTAIN", evidence_ids=[])],
            dashboard_actions=dashboard_actions,
            abstained=True,
            mode="Deterministic evidence mode",
        )

    forecast_id = str(row["forecast_id"])
    price_id = f"EV-{forecast_id}-PRICE"
    calendar_id = f"EV-{forecast_id}-CALENDAR"
    warning = str(row["warning_level"])
    pct = float(row["projected_change_pct"])
    predicted = float(row["predicted_price"])
    current = float(row["current_price"])
    province = str(row["province_name"])
    commodity = str(row["commodity_name"])
    market = str(row["market_level"])
    horizon = int(row["horizon_days"])

    if any(term in message.lower() for term in ["evidence", "bukti", "fresh", "stale", "kualitas", "quality"]):
        available = [str(item.get("modality")) for item in evidence.get("items", []) if item.get("available")]
        unavailable = [str(item.get("modality")) for item in evidence.get("items", []) if not item.get("available")]
        summary = "Evidence status is explicit: available context includes " + (", ".join(available) or "none") + "; unavailable in this artifact includes " + (", ".join(unavailable) or "none") + "."
    else:
        summary = f"{province} is {warning} under the product warning rule: {commodity} at {market} is projected to move {_display_pct(pct)} over {horizon} days, from {_display_idr(current)} to {_display_idr(predicted)}."
    reasons = [
        CopilotReason(
            text="The price observation at the forecast origin is available from the PIHPS source snapshot; availability is not model attribution.",
            evidence_ids=[price_id],
        ),
        CopilotReason(
            text="Model attribution, shock probability, propagation probability, and uncertainty interval are not available for this forecast artifact.",
            evidence_ids=[calendar_id] if any(item.get("evidence_id") == calendar_id for item in evidence.get("items", [])) else [],
        ),
    ]
    actions: list[AnalystAction] = [AnalystAction(action_id="VERIFY_MARKET_PRICE", evidence_ids=[price_id])]
    if warning_rank(warning) >= warning_rank("ELEVATED"):
        actions.append(AnalystAction(action_id="ESCALATE_HUMAN_REVIEW", evidence_ids=[price_id]))
    return CopilotResponse(
        summary=summary,
        reasons=reasons,
        actions=actions,
        dashboard_actions=dashboard_actions,
        abstained=False,
        mode="Deterministic evidence mode",
    )
