"use client";

import { useCallback, useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, Database, MapPinned, Sparkles } from "lucide-react";
import dynamic from "next/dynamic";
import { api } from "@/lib/api";
import type { Alert } from "@/lib/types";
import { useDashboardStore } from "@/stores/dashboard";
import { FilterBar } from "@/components/filters/FilterBar";
import { Panel } from "@/components/common/Panel";
import { StatusBadge } from "@/components/common/StatusBadge";
import { shortDate } from "@/components/common/format";
import { ForecastPanel } from "@/components/forecast/ForecastPanel";
import { AlertQueue } from "@/components/alerts/AlertQueue";
import { ReplayTimeline } from "@/components/replay/ReplayTimeline";
import { CopilotPanel } from "@/components/copilot/CopilotPanel";

const IndonesiaMap = dynamic(() => import("@/components/map/IndonesiaMap").then((module) => module.IndonesiaMap), { ssr: false, loading: () => <Panel className="h-[430px] lg:h-[560px]"><div className="flex h-full items-center justify-center text-sm text-slate-500">Loading national map…</div></Panel> });

export default function OverviewPage() {
  const state = useDashboardStore();
  const setDashboard = useDashboardStore((value) => value.set);
  const metadata = useQuery({ queryKey: ["metadata"], queryFn: api.metadata });
  useEffect(() => { if (metadata.data?.latest_origin && !state.origin) setDashboard({ origin: metadata.data.latest_origin }); }, [metadata.data?.latest_origin, state.origin, setDashboard]);
  useEffect(() => { const params = new URLSearchParams(window.location.search); const values: Record<string, unknown> = {}; if (params.get("province")) values.selectedProvince = params.get("province"); if (params.get("commodity")) values.commodity = params.get("commodity"); if (params.get("market")) values.marketLevel = params.get("market"); if (params.get("horizon")) values.horizon = Number(params.get("horizon")); if (Object.keys(values).length) setDashboard(values as never); // URL is a convenience for demo narration.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  useEffect(() => { if (!state.origin) return; const params = new URLSearchParams({ province: state.selectedProvince, commodity: state.commodity, market: state.marketLevel, horizon: String(state.horizon) }); window.history.replaceState(null, "", `/?${params.toString()}`); }, [state.origin, state.selectedProvince, state.commodity, state.marketLevel, state.horizon]);
  const params = { origin: state.origin || undefined, commodity: state.commodity, market_level: state.marketLevel, horizon: state.horizon };
  const forecasts = useQuery({ queryKey: ["forecasts", params], queryFn: () => api.forecasts(params), enabled: Boolean(metadata.data) });
  const alerts = useQuery({ queryKey: ["alerts", params], queryFn: () => api.alerts({ ...params, limit: 100 }), enabled: Boolean(metadata.data) });
  const geojson = useQuery({ queryKey: ["provinces", params], queryFn: () => api.provinces(params), enabled: Boolean(metadata.data) });
  const selected = forecasts.data?.find((item) => item.province_code === state.selectedProvince) || forecasts.data?.[0];
  const selectProvince = useCallback((code: string, forecastId?: string) => setDashboard({ selectedProvince: code, selectedForecastId: forecastId || "" }), [setDashboard]);
  const onAlert = (alert: Alert) => setDashboard({ selectedProvince: alert.province_code, selectedForecastId: alert.forecast_id });
  const counts = (alerts.data || []).reduce((acc, row) => { acc[row.warning_level] = (acc[row.warning_level] || 0) + 1; return acc; }, {} as Record<string, number>);
  if (metadata.isLoading) return <Loading />;
  if (metadata.isError || !metadata.data) return <ErrorState message="PasarPulse API is unavailable. Start the FastAPI service and reload the dashboard." />;
  const missingOnMap = geojson.data?.features.filter((feature) => !feature.properties.has_forecast).length ?? Math.max(0, metadata.data.province_count_in_geometry - metadata.data.province_count_in_forecast);
  return <div className="space-y-4"><div className="flex flex-wrap items-start justify-between gap-4"><div><div className="mb-2 flex items-center gap-3"><h1 className="text-2xl font-semibold tracking-tight text-white lg:text-3xl">National early-warning command center</h1><StatusBadge label={metadata.data.mode_label} /></div><p className="max-w-2xl text-sm text-slate-400">From monitoring what happened to anticipating what may happen next. Start with projected price-shock risk, then inspect evidence before deciding where an analyst should look next.</p></div><div className="flex items-center gap-2 rounded-xl border border-cyanpulse/20 bg-cyanpulse/5 px-3 py-2 text-xs text-cyanpulse"><Database size={14} /> Data healthy · {metadata.data.province_count_in_forecast}/38 provinces with replay coverage</div></div><FilterBar metadata={metadata.data} /><div className="grid gap-4 lg:grid-cols-[minmax(0,1.7fr)_minmax(360px,.95fr)]"><IndonesiaMap geojson={geojson.data} layer={state.layer} onSelect={selectProvince} /><ForecastPanel forecast={selected} /></div><div className="grid grid-cols-2 gap-3 md:grid-cols-4"><Kpi icon={<AlertTriangle size={15} />} label="High" value={counts.HIGH || 0} color="text-red-300" /><Kpi icon={<Sparkles size={15} />} label="Elevated" value={counts.ELEVATED || 0} color="text-orange-200" /><Kpi icon={<MapPinned size={15} />} label="Watch" value={counts.WATCH || 0} color="text-amberpulse" /><Kpi icon={<Database size={15} />} label="Insufficient" value={missingOnMap} color="text-slate-400" /></div><AlertQueue alerts={alerts.data || []} onSelect={onAlert} compact /><ReplayTimeline origins={metadata.data.forecast_origins} /><CopilotPanel forecast={selected} /></div>;
}
function Kpi({ icon, label, value, color }: { icon: React.ReactNode; label: string; value: number; color: string }) { return <div className="rounded-xl border border-line/70 bg-panel/70 px-4 py-3"><div className="flex items-center gap-2 text-[10px] font-bold uppercase tracking-[.13em] text-slate-500">{icon}{label}</div><div className={`mt-1 text-2xl font-semibold ${color}`}>{value}</div></div>; }
function Loading() { return <div className="space-y-4"><div className="h-24 animate-pulse rounded-2xl bg-panel" /><div className="h-12 animate-pulse rounded-2xl bg-panel" /><div className="grid gap-4 lg:grid-cols-[1.7fr_.95fr]"><div className="h-[560px] animate-pulse rounded-2xl bg-panel" /><div className="h-[560px] animate-pulse rounded-2xl bg-panel" /></div></div>; }
function ErrorState({ message }: { message: string }) { return <Panel title="Forecast snapshot unavailable" eyebrow="Action required"><div className="p-8 text-sm text-slate-400">{message}<div className="mt-4 rounded-lg border border-amberpulse/30 bg-amberpulse/5 p-3 text-xs text-amber-100">The application is designed to remain usable in Benchmark Only mode when forecast files are missing.</div></div></Panel>; }
