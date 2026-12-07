// Site Intelligence Scanner — everything the Explore scan knows about a point,
// gathered from several sources of very different certainty. Each section of
// the result carries a `source` so the card can badge it honestly:
//   model     — computed now by the Onction grid API, from its fixed dataset
//   live/delayed/snapshot for DisCo supply — see features/feeders/useFeederLive.js
//   onction   — Onction's own deal data
//   estimate  — a rule of thumb, not a measurement
//
// Pure functions + fetches only; the map drawing lives in useSiteScan.js.

import * as turf from "@turf/turf";
import { gridApi } from "@/lib/gridApi";
import { CI_CUSTOMERS } from "@/data";

// Which DisCo serves each state. State-level only: DisCo boundaries follow
// feeders, not state lines, so border areas can differ.
const STATE_DISCOS = {
  "federal capital territory": ["AEDC"], "fct": ["AEDC"], "abuja": ["AEDC"],
  "kogi": ["AEDC"], "niger": ["AEDC"], "nasarawa": ["AEDC"],
  "edo": ["BEDC"], "delta": ["BEDC"], "ondo": ["BEDC"], "ekiti": ["BEDC"],
  "lagos": ["EKEDC", "IKEDC"],
  "enugu": ["EEDC"], "anambra": ["EEDC"], "imo": ["EEDC"], "ebonyi": ["EEDC"], "abia": ["EEDC", "APL"],
  "oyo": ["IBEDC"], "ogun": ["IBEDC"], "osun": ["IBEDC"], "kwara": ["IBEDC"],
  "plateau": ["JEDC"], "benue": ["JEDC"], "bauchi": ["JEDC"], "gombe": ["JEDC"],
  "kaduna": ["KAEDCO"], "kebbi": ["KAEDCO"], "sokoto": ["KAEDCO"], "zamfara": ["KAEDCO"],
  "kano": ["KEDCO"], "katsina": ["KEDCO"], "jigawa": ["KEDCO"],
  "rivers": ["PHEDC"], "bayelsa": ["PHEDC"], "akwa ibom": ["PHEDC"], "cross river": ["PHEDC"],
  "adamawa": ["YEDC"], "borno": ["YEDC"], "yobe": ["YEDC"], "taraba": ["YEDC"],
};
const SPLIT_NOTES = {
  lagos: "Lagos is split between Eko (south) and Ikeja (north) DisCos.",
  abia: "Aba and its environs are served by APL (Aba Power); the rest of Abia by EEDC.",
};

export function discosForState(state) {
  const key = String(state || "").toLowerCase().replace(/\s+state$/, "").trim();
  return { ids: STATE_DISCOS[key] || [], note: SPLIT_NOTES[key] || null };
}

// Rough annual PV yield by latitude — Nigeria runs from ~1,300 kWh/kWp/yr on
// the humid coast to ~1,750 in the Sahel north. A placeholder until PVGIS /
// NASA POWER is wired in; always shown as an estimate.
export function solarYieldEstimate(lat) {
  const t = Math.min(1, Math.max(0, (lat - 4.3) / (13.9 - 4.3)));
  return Math.round((1300 + t * 450) / 10) * 10;
}

// Place name + state / LGA for a point, via the server (which caches the
// address lookup and takes state / LGA from the official boundaries).
export async function reverseGeocode(lat, lng, signal) {
  const d = await gridApi.geocodeReverse(lat, lng, { signal });
  return {
    place: d.name && d.lga && d.name !== d.lga ? `${d.name}, ${d.lga}` : d.name || d.lga,
    state: d.state, lga: d.lga, address: d.address,
    country: d.inNigeria ? "ng" : null,
  };
}

// How available a GenCo's capacity is, from the free-text `commitment` field.
export function availabilityOf(commitment) {
  const c = String(commitment || "").toLowerCase();
  if (c === "free") return { key: "available", label: "Available" };
  if (c.includes("over")) return { key: "over", label: "Over-committed" };
  if (c.includes("earmark")) return { key: "earmarked", label: "Earmarked" };
  if (c.includes("commit")) return { key: "committed", label: "Committed" };
  return { key: "unknown", label: "No data" };
}

// GenCo tariff grossed up for transmission losses: what a delivered kWh of
// energy costs before TCN / DisCo wheeling charges (not modelled yet).
export function indicativeNgnKwh(tariff, lossPct) {
  if (tariff == null || lossPct == null || lossPct >= 100) return null;
  return tariff / (1 - lossPct / 100);
}

// AT&C&C (aggregate technical, commercial & collection) loss — what's lost
// between energy delivered to the DisCo network and energy actually paid
// for. Only some DisCos have a figure of their own in the scenario table;
// for the rest every scenario is shown and none is picked.
const DISCO_ATCC_SCENARIO = { EKEDC: "eko_2026", IBEDC: "ibedc" };

// Grid loss and AT&C&C stacked, per scenario: share of each generated kWh
// that's paid for, total loss, and the GenCo tariff spread over paid-for kWh.
// gridLossPct / tariff may be null (no grid source yet): rows still carry
// the AT&C&C figure itself.
export function atccStack({ scenarios, discoIds = [], gridLossPct = null, tariff = null }) {
  const matched = new Set(discoIds.map(id => DISCO_ATCC_SCENARIO[id]).filter(Boolean));
  const grid = gridLossPct != null ? gridLossPct / 100 : null;
  const rows = (scenarios || [])
    .filter(a => a.atcc_pct > 0)  // "gross" (0%) is the no-loss baseline, not a scenario
    .map(a => {
      const recovered = grid != null ? (1 - grid) * (1 - a.atcc_pct / 100) : null;
      return {
        ...a,
        forDisco: matched.has(a.code),
        recoveredPct: recovered != null ? Math.round(recovered * 1000) / 10 : null,
        totalLossPct: recovered != null ? Math.round((1 - recovered) * 1000) / 10 : null,
        ngnPerPaidKwh: recovered && tariff != null ? tariff / recovered : null,
      };
    });
  return { rows, matched: rows.filter(r => r.forDisco) };
}

// AT&C&C lines for the cards' "Copy summary". best: { name, loss_pct,
// tariff_ngn_kwh } of the route the energy takes, or null.
export function atccSummaryLines({ scenarios, discoIds = [], best = null }) {
  const { rows, matched } = atccStack({ scenarios, discoIds, gridLossPct: best?.loss_pct ?? null, tariff: best?.tariff_ngn_kwh ?? null });
  if (!rows.length) return [];
  const lines = [`AT&C&C loss scenarios${best ? ` (with ${best.name}'s ${best.loss_pct}% grid loss)` : ""}:`];
  rows.forEach(r => lines.push(
    `  ${r.forDisco ? "* " : ""}${r.label}: ${r.atcc_pct}% AT&C&C` +
    (r.totalLossPct != null ? ` → ${r.totalLossPct}% total loss, ${r.recoveredPct}% of energy paid for` : "") +
    (r.ngnPerPaidKwh != null ? `, ~₦${r.ngnPerPaidKwh.toFixed(1)}/paid kWh` : "")));
  if (discoIds.length && !matched.length) lines.push(`  (No AT&C&C figure on record for ${discoIds.join(" / ")}; scenarios shown for comparison.)`);
  return lines;
}

const AVAIL_RANK = { available: 0, earmarked: 1, committed: 2, over: 3, unknown: 4 };

// Available capacity first, then cheapest delivered energy, then shortest.
export function rankSources(results) {
  return results
    .map(r => ({ ...r, availability: availabilityOf(r.commitment), indicativeNgnKwh: indicativeNgnKwh(r.tariff_ngn_kwh, r.loss_pct) }))
    .sort((a, b) =>
      AVAIL_RANK[a.availability.key] - AVAIL_RANK[b.availability.key] ||
      (a.indicativeNgnKwh ?? Infinity) - (b.indicativeNgnKwh ?? Infinity) ||
      a.total_km - b.total_km);
}

export function nearbyDemand(lat, lng, offtakers, radiusKm = 30) {
  const here = turf.point([lng, lat]);
  const within = (x, y) => turf.distance(here, turf.point([x, y]), { units: "kilometers" }) <= radiusKm;
  const offs = (offtakers || []).filter(o => o.lat != null && within(o.lon, o.lat));
  const ci = CI_CUSTOMERS.filter(c => within(c.lng, c.lat));
  return {
    radiusKm,
    offtakers: offs.map(o => o.name),
    offtakerMw: offs.reduce((a, o) => a + (o.capacity_mw || 0), 0),
    ciCount: ci.length,
    ciNames: ci.slice(0, 4).map(c => c.name),
  };
}

// Nearest built substation of any kind. When it's much closer than the
// nearest injection point (e.g. a site beside Jebba 330 kV), the card says so
// — otherwise "far from the grid" reads as wrong to anyone who knows the area.
export function nearestBuiltSubstation(lat, lng, substations) {
  const here = turf.point([lng, lat]);
  let best = null;
  for (const s of substations || []) {
    if (s.status !== "existing") continue;
    const km = turf.distance(here, turf.point([s.lon, s.lat]), { units: "kilometers" });
    if (!best || km < best.km) best = { name: s.name, kv: s.voltage_kv, injection: s.is_injection, km: Math.round(km * 10) / 10 };
  }
  return best;
}

// DisCo supply figures for the given DisCos from the current feeder data
// (live or snapshot — whatever useFeederLive has).
export function discoSupply(ids, feederData) {
  return ids
    .map(id => ({ id, ...feederData.discos[id] }))
    .filter(d => d.feeders)
    .map(d => ({
      ...d,
      onlinePct: Math.round((100 * d.online) / d.feeders),
      availabilityPct: Math.min(100, Math.round((100 * d.avgUptimeH) / feederData.hoursElapsed)),
    }));
}

// Runs every lookup for a point in parallel, reporting each section as it
// lands via onUpdate(partial) so the card fills in progressively.
// withSources=false skips the GenCo ranking (a route's end-points don't need it).
// supplyNode: join the grid at this substation instead of the nearest listed
// supply point (the user's choice).
export async function runSiteScan({ lat, lng, offtakers, substations, signal, onUpdate, withSources = true, supplyNode = null }) {
  const result = {
    lat, lng,
    solar: { source: "estimate", kwhPerKwp: solarYieldEstimate(lat) },
    demand: { source: "onction", ...nearbyDemand(lat, lng, offtakers) },
    location: { status: "loading" },
    sources: withSources ? { status: "loading" } : { status: "skipped" },
    supply: { status: "loading" },
  };
  onUpdate({ ...result });

  const location = reverseGeocode(lat, lng, signal)
    .then(loc => {
      const { ids, note } = discosForState(loc.state);
      result.location = { status: "ready", ...loc };
      result.supply = ids.length
        ? { status: "ready", discoIds: ids, note }
        : { status: "empty", message: loc.country && loc.country !== "ng" ? "Outside Nigeria" : "DisCo not identified for this point" };
    })
    .catch(err => {
      if (signal?.aborted) return;
      result.location = { status: "error", message: err.message };
      result.supply = { status: "error", message: "Needs the location lookup" };
    })
    .finally(() => { if (!signal?.aborted) onUpdate({ ...result }); });

  const sources = !withSources ? Promise.resolve() : gridApi.bestSource({ lat, lng, toNode: supplyNode, preferState: true }, { signal })
    .then(({ results, dest_join: join }) => {
      const ranked = rankSources(results);
      const best = ranked[0];
      result.sources = {
        status: ranked.length ? "ready" : "empty", source: "model",
        ranked, top: ranked.slice(0, 3), total: ranked.length,
        injectionNode: best?.injection_node, lastMileKm: best?.last_mile_km,
        lastMileRoad: !!best?.last_mile_geometry, lastMileGeometry: best?.last_mile_geometry || null,
        nearestBuilt: nearestBuiltSubstation(lat, lng, substations),
        // auto = nearest listed supply point; manual = the user's choice.
        // confirmed = a listed supply point; options = nearby alternatives.
        choice: join?.choice || "auto", confirmed: join ? join.confirmed : true, options: join?.options || [],
        snap: join?.snap || null, state: join?.state || null,
      };
    })
    .catch(err => {
      if (signal?.aborted) return;
      result.sources = { status: "error", message: `Couldn't get grid sources: ${err.message}. Nothing below is estimated in its place.` };
    })
    .finally(() => { if (!signal?.aborted) onUpdate({ ...result }); });

  await Promise.allSettled([location, sources]);
  return result;
}

// Plain-text summary for "Copy summary" — something a C&I manager can paste
// straight into an email or chat.
export function scanSummaryText(scan, feeder, atccScenarios = []) {
  const lines = [];
  const where = scan.location?.place ? `${scan.location.place}${scan.location.state ? `, ${scan.location.state}` : ""}` : "Selected site";
  lines.push(`Onction site scan — ${where} (${scan.lat.toFixed(4)}°N, ${scan.lng.toFixed(4)}°E)`);
  const s = scan.sources;
  if (s?.status === "ready") {
    lines.push(`Grid connection: ${s.injectionNode}${s.choice === "manual" ? " (chosen by user)" : " (nearest listed supply point)"}, last mile ${s.lastMileKm} km${s.lastMileRoad ? " by road" : " straight-line"}`);
    if (!s.confirmed) lines.push(`  Note: ${s.injectionNode} is not confirmed as a C&I supply point in Onction's data; figures assume it could supply this site.`);
    lines.push("Best grid sources:");
    s.top.forEach((r, i) => lines.push(
      `  ${i + 1}. ${r.genco} — ${r.availability.label}, ${r.total_km} km route, ${r.loss_pct}% grid loss (estimate)` +
      (r.indicativeNgnKwh ? `, ~₦${r.indicativeNgnKwh.toFixed(1)}/kWh energy + grid losses` : "")));
    lines.push("  (Grid losses are screening estimates; last-mile losses and wheeling charges are not included.)");
  }
  if (scan.supply?.status === "ready" && feeder) {
    const when = `${feeder.mode === "snapshot" ? "snapshot" : "live"} ${new Date(feeder.data.capturedAt).toISOString().slice(0, 16).replace("T", " ")} UTC`;
    discoSupply(scan.supply.discoIds, feeder.data).forEach(d => lines.push(
      `${d.id} supply (${when}): ${d.online}/${d.feeders} feeders online, ~${d.availabilityPct}% availability today, ${d.shedding} shedding`));
  }
  const top = s?.status === "ready" ? s.top[0] : null;
  const best = top ? { name: top.genco, loss_pct: top.loss_pct, tariff_ngn_kwh: top.tariff_ngn_kwh } : null;
  lines.push(...atccSummaryLines({ scenarios: atccScenarios, discoIds: scan.supply?.discoIds || [], best }));
  lines.push(`Solar resource (estimate): ~${scan.solar.kwhPerKwp} kWh/kWp/yr`);
  if (scan.demand) lines.push(`Within ${scan.demand.radiusKm} km: ${scan.demand.offtakers.length} Onction offtakers (${scan.demand.offtakerMw} MW), ${scan.demand.ciCount} C&I anchor loads`);
  return lines.join("\n");
}
