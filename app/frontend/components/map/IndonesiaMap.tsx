"use client";

import "maplibre-gl/dist/maplibre-gl.css";
import maplibregl, { type Map as MapLibreMap } from "maplibre-gl";
import { useEffect, useRef, useState } from "react";
import type { GeoJson } from "@/lib/types";
import { Panel } from "@/components/common/Panel";

const riskColors: any = ["match", ["get", "warning_level"], "HIGH", "#d95758", "ELEVATED", "#d8874a", "WATCH", "#c99e4f", "STABLE", "#467487", "#35465b"];
const changeColors: any = ["interpolate", ["linear"], ["coalesce", ["get", "projected_change_pct"], 0], -5, "#36576d", 0, "#294052", 5, "#c99e4f", 10, "#d8874a", 20, "#d95758"];
const evidenceColors: any = ["match", ["get", "evidence_status"], "AVAILABLE_CONTEXT", "#3f9aa3", "INSUFFICIENT", "#35465b", "#536579"];

export function IndonesiaMap({ geojson, layer, onSelect }: { geojson?: GeoJson; layer: string; onSelect: (provinceCode: string, forecastId?: string) => void }) {
  const ref = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MapLibreMap | null>(null);
  const [hovered, setHovered] = useState<string | null>(null);
  useEffect(() => {
    if (!ref.current || !geojson || mapRef.current) return;
    const map = new maplibregl.Map({
      container: ref.current,
      style: { version: 8, sources: {}, layers: [{ id: "background", type: "background", paint: { "background-color": "#091625" } }] },
      center: [118, -2], zoom: 3.35, attributionControl: false,
    });
    mapRef.current = map;
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    map.on("load", () => {
      map.addSource("provinces", { type: "geojson", data: geojson as any });
      map.addLayer({ id: "province-fill", type: "fill", source: "provinces", paint: { "fill-color": riskColors, "fill-opacity": ["case", ["get", "has_forecast"], 0.78, 0.22] } });
      map.addLayer({ id: "province-line", type: "line", source: "provinces", paint: { "line-color": "#82a5b8", "line-opacity": 0.48, "line-width": 0.7 } });
      map.on("click", "province-fill", (event) => { const feature = event.features?.[0]; if (feature) onSelect(String(feature.properties?.province_code || ""), feature.properties?.forecast_id ? String(feature.properties.forecast_id) : undefined); });
      map.on("mousemove", "province-fill", (event) => { map.getCanvas().style.cursor = "pointer"; const feature = event.features?.[0]; setHovered(feature ? `${feature.properties?.province_name || "Province"} · ${feature.properties?.warning_level || "INSUFFICIENT"}` : null); });
      map.on("mouseleave", "province-fill", () => { map.getCanvas().style.cursor = ""; setHovered(null); });
    });
    return () => { map.remove(); mapRef.current = null; };
  }, [geojson, onSelect]);
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !geojson) return;
    const source = map.getSource("provinces") as maplibregl.GeoJSONSource | undefined;
    if (source) source.setData(geojson as any);
    if (map.getLayer("province-fill")) map.setPaintProperty("province-fill", "fill-color", layer === "change" ? changeColors : layer === "evidence" ? evidenceColors : riskColors);
  }, [geojson, layer]);
  const layerTitle = layer === "change" ? "Projected change %" : layer === "evidence" ? "Evidence availability" : "Projected price-shock risk";
  const evidenceLayer = layer === "evidence";
  return (
    <Panel className="relative h-[430px] overflow-hidden lg:h-[560px]" title="Indonesia risk map" eyebrow="National view" action={<div className="flex items-center gap-2 text-[10px] text-slate-400"><span className="h-2 w-2 rounded-full bg-cyanpulse" /> 38 provinces</div>}>
      <div ref={ref} className="h-[calc(100%-52px)] min-h-[375px] w-full" />
      <div className="pointer-events-none absolute bottom-4 left-4 rounded-lg border border-line/80 bg-ink/90 px-3 py-2 text-[10px] text-slate-300">
        <div className="mb-1 font-semibold uppercase tracking-[.13em] text-slate-500">{layerTitle}</div>
        <div className="flex gap-3">
          {evidenceLayer ? <><span><i className="mr-1 inline-block h-2 w-2 rounded-full bg-cyanpulse" />AVAILABLE</span><span><i className="mr-1 inline-block h-2 w-2 rounded-full bg-slate-500" />INSUFFICIENT</span></> : <><span><i className="mr-1 inline-block h-2 w-2 rounded-full bg-red-400" />HIGH</span><span><i className="mr-1 inline-block h-2 w-2 rounded-full bg-orange-300" />ELEVATED</span><span><i className="mr-1 inline-block h-2 w-2 rounded-full bg-amber-200" />WATCH</span><span><i className="mr-1 inline-block h-2 w-2 rounded-full bg-slate-500" />INSUFFICIENT</span></>}
        </div>
      </div>
      {hovered && <div className="pointer-events-none absolute right-4 bottom-4 rounded-lg border border-cyanpulse/30 bg-ink/95 px-3 py-2 text-xs font-medium text-white">{hovered}</div>}
    </Panel>
  );
}
