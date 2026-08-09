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


def evidence_payload(
    row: pd.Series | None,
    evidence: dict[str, Any],
    context: CopilotContext,
    alert_rows: list[pd.Series] | None = None,
) -> dict[str, Any]:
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
            "feature_version": str(row.get("feature_version", "")),
            "unsupported_outputs": [
                "shock_probability",
                "propagation_probability",
                "SHAP / TimeSHAP / GNN explanations",
                "uncertainty intervals",
            ],
        }
    items = evidence.get("items", [])
    graph_item = next(
        (item for item in items if item.get("modality") == "Dynamic price dependence graph"),
        {},
    )
    ranking_context = []
    for alert in alert_rows or []:
        ranking_context.append(
            {
                "province_code": str(alert.get("province_code", "")),
                "province_name": str(alert.get("province_name", "")),
                "commodity_code": str(alert.get("commodity_code", "")),
                "market_level": str(alert.get("market_level", "")),
                "forecast_id": str(alert.get("forecast_id", "")),
                "projected_change_pct": float(alert.get("projected_change_pct", 0.0)),
                "warning_level": str(alert.get("warning_level", "")),
                "predicted_price": float(alert.get("predicted_price", 0.0)),
            }
        )
    safe_evidence = {
        "evidence_quality_score": evidence.get("evidence_quality_score"),
        "items": items,
        "attribution_available": bool(evidence.get("attribution_available", False)),
        "attribution_note": evidence.get("attribution_note", "Model attribution is not available for this snapshot."),
        "abstention_required": bool(evidence.get("abstention_required", False)),
        "abstention_reason": evidence.get("abstention_reason"),
        "model": evidence.get("model", forecast.get("model")),
        "model_feature_contract": evidence.get("model_feature_contract", forecast.get("feature_version")),
        "model_modalities": evidence.get("model_modalities", []),
        "ranking_context": ranking_context,
    }
    return {
        "context": context.model_dump() if hasattr(context, "model_dump") else context.dict(),
        "forecast": forecast,
        "evidence_quality": safe_evidence,
        "modalities": safe_evidence["items"],
        "dominant_evidence": [],
        "graph_paths": graph_item.get("values", {}).get("edges", []),
        "abstention": {"required": safe_evidence["abstention_required"], "reason": safe_evidence["abstention_reason"] or ""},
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
    items = [item for item in evidence.get("items", []) if isinstance(item, dict)]
    by_modality = {str(item.get("modality")): item for item in items}
    price_item = by_modality.get("Price", {})
    price_id = str(price_item.get("evidence_id", ""))
    warning = str(row["warning_level"])
    pct = float(row["projected_change_pct"])
    predicted = float(row["predicted_price"])
    current = float(row["current_price"])
    province = str(row["province_name"])
    commodity = str(row["commodity_name"])
    market = str(row["market_level"])
    horizon = int(row["horizon_days"])

    selected_contract = str(evidence.get("model_feature_contract") or row.get("feature_version", "feature contract unavailable"))
    available = [str(item.get("modality")) for item in items if item.get("available")]
    unavailable = [str(item.get("modality")) for item in items if not item.get("available")]
    base_summary = f"{province} is {warning} under the product warning rule: {commodity} at {market} is projected to move {_display_pct(pct)} over {horizon} days, from {_display_idr(current)} to {_display_idr(predicted)}."
    if any(term in message.lower() for term in ["evidence", "bukti", "fresh", "stale", "kualitas", "quality", "modality", "modalitas"]):
        summary = (
            f"{base_summary} Loaded evidence is available for {', '.join(available) or 'none'}; "
            f"unavailable or unusable context is {', '.join(unavailable) or 'none'}. "
            f"The selected model contract is {selected_contract}."
        )
    elif any(term in message.lower() for term in ["highest risk", "most dangerous", "top alert", "paling berisiko", "tertinggi"]):
        ranking = alert_rows or []
        if ranking:
            names = ", ".join(
                f"{item['province_name']} ({_display_pct(float(item['projected_change_pct']))})"
                for item in ranking[:5]
            )
            summary = f"The loaded ranking for this context is ordered by projected movement: {names}."
        else:
            summary = base_summary + " A broader alert ranking is not loaded for this Copilot request."
    else:
        summary = base_summary

    reasons: list[CopilotReason] = []
    for modality in ["Price", "Calendar", "Weather", "Production", "Satellite", "Markets & static connectivity", "Dynamic price dependence graph"]:
        item = by_modality.get(modality)
        if not item:
            continue
        evidence_id = str(item.get("evidence_id", ""))
        status = str(item.get("status", "UNKNOWN")).lower()
        if item.get("available") and item.get("used_by_model"):
            text = f"{modality} is {status} and included in the selected {selected_contract} feature contract; that inclusion is not a signed model attribution."
        elif item.get("available"):
            text = f"{modality} is {status} in the loaded panel but is context-only for the selected {selected_contract} contract; it does not explain the forecast by itself."
        else:
            text = f"{modality} is {status} and is not available as usable evidence for this forecast artifact."
        if modality == "Dynamic price dependence graph" and item.get("available"):
            edge_count = item.get("values", {}).get("edge_count")
            text = f"The dynamic graph exposes {edge_count} candidate model-inferred price-dependence edges for this context; it is not a confirmed shipment graph or a propagation probability."
        reasons.append(CopilotReason(text=text, evidence_ids=[evidence_id] if evidence_id else []))
    reasons.append(
        CopilotReason(
            text="SHAP/TimeSHAP/GNN attribution, shock probability, propagation probability, and uncertainty intervals are not available for this forecast artifact.",
            evidence_ids=[],
        )
    )

    actions: list[AnalystAction] = [AnalystAction(action_id="VERIFY_MARKET_PRICE", evidence_ids=[price_id] if price_id else [])]
    lower = message.lower()
    production_id = str(by_modality.get("Production", {}).get("evidence_id", ""))
    static_id = str(by_modality.get("Markets & static connectivity", {}).get("evidence_id", ""))
    if any(term in lower for term in ["supply", "production", "produksi", "pasokan"]) and production_id:
        actions.append(AnalystAction(action_id="VERIFY_SUPPLY", evidence_ids=[production_id]))
    if any(term in lower for term in ["logistics", "distribution", "distribusi", "logistik"]) and static_id:
        actions.append(AnalystAction(action_id="REVIEW_LOGISTICS", evidence_ids=[static_id]))
    if any(not item.get("available") for item in items) and any(term in lower for term in ["evidence", "stale", "missing", "bukti", "fresh"]):
        missing_ids = [str(item.get("evidence_id")) for item in items if not item.get("available") and item.get("evidence_id")]
        actions.append(AnalystAction(action_id="REVIEW_DISTRIBUTION", evidence_ids=missing_ids[:3]))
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
