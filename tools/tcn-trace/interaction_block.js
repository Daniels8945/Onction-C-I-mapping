    // ── One hover/click dispatcher for substations, lines and loops ─────────
    // These three overlap everywhere (a substation sits on its lines, which sit
    // on the loop bands), and per-layer handlers all fired on the same click and
    // fought over one hover label. Instead, one map-level handler picks the
    // single topmost thing under the pointer by priority:
    //   Onction markers (GenCo/DisCo/Offtaker/C&I/Traders — their own handlers win)
    //   > substation > transmission line > TCN loop.
    // Hover shows a short card that follows the pointer (mouse only, explore mode);
    // click opens one detail card on the map (replacing any previous one) and
    // fills the sidebar's Selected Feature panel.
    const statusLabelOf = status => status === "proposed" ? "Proposed (not yet built)" : status === "ongoing" ? "Ongoing (under construction)" : "Existing (in service)";
    const STATUS_COLOR = Object.fromEntries(TX_LINE_STATUS.map(s => [s.key, s.color]));
    const SUB_LAYERS  = SUB_STATUS_KEYS.flatMap(k => [`grid-sub-ring-outer-${k}`, `grid-sub-ring-inner-${k}`, `grid-sub-labels-${k}`]);
    const END_LAYERS  = TX_LINE_STATUS.map(s => `grid-edge-ends-${s.key}`);
    const EDGE_LAYERS = TX_LINE_STATUS.map(s => `grid-edge-${s.key}`);
    const LOOP_LAYERS = TCN_LOOPS.map(loop => `tcn-loop-${loop.id}`);
    const YIELD_LAYERS = ["grid-genco-circle", "grid-disco-circle", "grid-offtaker-circle", "gencos-marker", "discos-circle", "ci-circle", "traders-circle"];
    const canHover = window.matchMedia?.("(hover: hover) and (pointer: fine)").matches ?? true;
    const present = ids => ids.filter(id => map.getLayer(id));
    const fmtKm = km => `${Math.round(Number(km))} km`;
    const subByName = name => gridAtlasDataRef.current?.substations.find(s => s.name === name);
    const edgesAt = name => (gridAtlasDataRef.current?.edges || []).filter(e => e.from_node === name || e.to_node === name);
    const loopsAt = name => TCN_LOOPS.filter(l => l.nodes.includes(name));
    const loopNum = l => l.id.replace("loop", "Loop ");

    // Hit test with a few pixels of slack, so thin lines are easy to catch.
    function pick(point) {
      const box = [[point.x - 5, point.y - 5], [point.x + 5, point.y + 5]];
      const q = ids => { const l = present(ids); return l.length ? map.queryRenderedFeatures(box, { layers: l }) : []; };
      if (q(YIELD_LAYERS).length) return null;
      const sub = q(SUB_LAYERS)[0] || q(END_LAYERS)[0];
      if (sub) { const s = subByName(sub.properties.name); if (s) return { kind: "sub", key: `sub:${s.name}`, s }; }
      const loopHits = q(LOOP_LAYERS);
      const edge = q(EDGE_LAYERS)[0];
      if (edge) {
        const p = edge.properties, ids = [...new Set(loopHits.map(f => f.properties.loopId))];
        return { kind: "edge", key: `edge:${p.from_node}|${p.to_node}|${p.status}`, p, loopsHere: TCN_LOOPS.filter(l => ids.includes(l.id)) };
      }
      const loopF = loopHits[0];
      if (loopF) return { kind: "loop", key: `loop:${loopF.properties.loopId}`, f: loopF, loop: TCN_LOOPS.find(l => l.id === loopF.properties.loopId) };
      return null;
    }

    const row = (k, v) => `<div class="nga-popup-row"><span class="nga-popup-key">${esc(k)}</span><span class="nga-popup-val">${v}</span></div>`;
    const chip = (text, color) => `<span class="nga-chip"><i style="background:${esc(color)}"></i>${esc(text)}</span>`;
    const card = (title, sub, body) => `<div class="nga-popup nga-card"><p class="nga-popup-title">${esc(title)}</p><p class="nga-popup-sub">${esc(sub)}</p>${body}</div>`;

    // What each kind of thing *is*, in one plain sentence, for the hover card.
    const subWhat = s => s.is_injection
      ? "Bulk supply point: steps 330kV transmission down to 132kV and feeds DisCo networks around it."
      : `Switching/transforming station on the ${s.voltage_kv}kV grid — lines meet here so power can be routed onward.`;
    const lineWhat = p => p.status === "existing"
      ? "In-service high-voltage line carrying bulk power between the two stations. Used by the route calculator."
      : p.status === "ongoing"
        ? "Line under construction — shown for planning; not used for routing until commissioned."
        : "Planned line on TCN's expansion map — not built yet; shown for planning only.";
    const LOOP_WHAT = "A closed ring of 330kV lines. If one line in the ring trips, power can still reach every station on it the other way round.";

    function hoverHTML(hit) {
      if (hit.kind === "sub") {
        const s = hit.s, n = edgesAt(s.name).length;
        return card(s.name, `TCN substation · ${s.voltage_kv}kV`,
          `<p class="nga-card-desc">${esc(subWhat(s))}</p>${row("Status", esc(statusLabelOf(s.status)))}${row("Lines", String(n))}<p class="nga-card-hint">Click for location &amp; details</p>`);
      }
      if (hit.kind === "edge") {
        const p = hit.p;
        return card(`${p.from_node} — ${p.to_node}`, "Transmission line",
          `<p class="nga-card-desc">${esc(lineWhat(p))}</p>${row("Status", chip(statusLabelOf(p.status), STATUS_COLOR[p.status] || "#888"))}${row("Length", fmtKm(p.km))}${hit.loopsHere.length ? row("Runs along", hit.loopsHere.map(l => chip(loopNum(l), l.color)).join(" ")) : ""}<p class="nga-card-hint">Click for details${hit.loopsHere.length ? " and to open the loop" : ""}</p>`);
      }
      const { loop, f } = hit, p = f.properties;
      return card(`${loopNum(loop)}: ${loop.name}`, `TCN 330kV loop · ${loop.status === "ongoing" ? "ongoing" : "existing"}`,
        `<p class="nga-card-desc">${esc(LOOP_WHAT)}</p>${row("Stations", String(loop.nodes.length - 1))}${p.builtKm != null ? row("Complete", `${Math.round(100 * p.builtKm / Math.max(1, p.builtKm + p.pendingKm))}%`) : ""}<p class="nga-card-hint">Click to highlight the loop</p>`);
    }

    // ── Hover ──
    let hoverKey = null, loopHoverId = null, loopSelectedId = null, clickKey = null;
    const setLoopHover = (id, hover) => { if (id !== null && id !== undefined) map.setFeatureState({ source: "tcn-loop-src", id }, { hover }); };
    function clearHover() {
      if (hoverKey) map.getCanvas().style.cursor = "";
      hoverKey = null; _hideHoverLabel(); setLoopHover(loopHoverId, false); loopHoverId = null;
    }
    map.on("mousemove", e => {
      if (modeRef.current !== "explore") { clearHover(); return; }
      const hit = pick(e.point);
      if (!hit) { clearHover(); return; }
      map.getCanvas().style.cursor = "pointer";
      const loopId = hit.kind === "loop" ? hit.f.id : null;
      if (loopId !== loopHoverId) { setLoopHover(loopHoverId, false); loopHoverId = loopId; setLoopHover(loopHoverId, true); }
      if (!canHover || hit.key === clickKey) { _hideHoverLabel(); hoverKey = hit.key; return; } // its click card is already open
      const at = hit.kind === "sub" ? [hit.s.lon, hit.s.lat] : e.lngLat;
      if (hit.key !== hoverKey) _hoverCard(map, at, hoverHTML(hit)); else hoverPopupRef.current?.setLngLat(at);
      hoverKey = hit.key;
    });
    map.getCanvas().addEventListener("mouseleave", clearHover);
    map.on("dragstart", () => _hideHoverLabel());

    // ── Click ──
    let clickPopup = null;
    const openClickCard = (lngLat, html) => {
      clickPopup?.remove();
      clickPopup = new maplibregl.Popup({ closeButton: true, closeOnClick: true, maxWidth: "300px", offset: 12, className: "nga-click-card" })
        .setLngLat(lngLat).setHTML(html).addTo(map);
      clickPopup.on("close", () => { if (clickPopup && !clickPopup.isOpen()) clickKey = null; });
      return clickPopup;
    };
    const dimLoops = keepId => gridLoopFeaturesRef.current.forEach((f, idx) =>
      map.setFeatureState({ source: "tcn-loop-src", id: idx }, { dim: keepId != null && f.properties.loopId !== keepId }));

    map.on("click", e => {
      if (modeRef.current !== "explore") return;
      const hit = pick(e.point);
      if (!hit) { clickPopup?.remove(); clickKey = null; if (loopSelectedId) { loopSelectedId = null; dimLoops(null); } return; }
      _hideHoverLabel();

      if (hit.kind === "sub") {
        const s = hit.s, lines = edgesAt(s.name), loops = loopsAt(s.name);
        const lineRows = lines
          .map(ed => ({ other: ed.from_node === s.name ? ed.to_node : ed.from_node, km: ed.km, status: ed.status }))
          .sort((a, b) => a.status.localeCompare(b.status) || a.km - b.km)
          .map(l => `<div class="nga-card-li">${chip(l.status, STATUS_COLOR[l.status] || "#888")} ${esc(l.other)} <span class="nga-card-muted">${fmtKm(l.km)}</span></div>`).join("");
        const coordTxt = `${Number(s.lat).toFixed(5)}°N, ${Number(s.lon).toFixed(5)}°E`;
        const pop = openClickCard([s.lon, s.lat], card(s.name, `TCN substation · ${s.voltage_kv}kV`,
          `<p class="nga-card-desc">${esc(subWhat(s))}</p>` +
          row("Status", esc(statusLabelOf(s.status))) +
          row("Voltage", `${esc(s.voltage_kv)}kV`) +
          row("Injection point", s.is_injection ? "Yes" : "No") +
          row("Coordinates", `<span class="nga-card-mono" title="Click to copy" data-copy="${esc(`${s.lat}, ${s.lon}`)}">${esc(coordTxt)}</span>`) +
          row("State", `<span data-slot="state">…</span>`) +
          row("LGA", `<span data-slot="lga">…</span>`) +
          (loops.length ? row("On TCN loops", esc(loops.map(loopNum).join(", "))) : "") +
          `<p class="nga-card-section">Connected lines (${lines.length})</p>${lineRows || '<p class="nga-card-muted">None mapped</p>'}`));
        clickKey = hit.key;
        const el = pop.getElement();
        el.querySelector("[data-copy]")?.addEventListener("click", ev => {
          navigator.clipboard?.writeText(ev.currentTarget.dataset.copy).then(() => { ev.currentTarget.textContent = "Copied ✓"; setTimeout(() => { ev.currentTarget && (ev.currentTarget.textContent = coordTxt); }, 1200); }).catch(() => {});
        });
        const fill = (state, lga) => {
          el.querySelector('[data-slot="state"]')?.replaceChildren(state);
          el.querySelector('[data-slot="lga"]')?.replaceChildren(lga);
        };
        gridApi.locate(s.lat, s.lon).then(r => fill(r.state || "Outside Nigeria", r.lga || "—")).catch(() => fill("unavailable", "unavailable"));
        setSelectedFeature({ name: s.name, type: "TCN Substation", rows: [
          ["Status", statusLabelOf(s.status)], ["Voltage", `${s.voltage_kv}kV`], ["Injection point", s.is_injection ? "Yes" : "No"],
          ["Coordinates", coordTxt], ["Lines", String(lines.length)], ...(loops.length ? [["Loops", loops.map(loopNum).join(", ")]] : []),
        ] });
        return;
      }

      if (hit.kind === "edge") {
        const p = hit.p, a = subByName(p.from_node), b = subByName(p.to_node);
        const kv = a && b ? Math.min(a.voltage_kv, b.voltage_kv) : null;
        const loops = hit.loopsHere;
        const straight = a && b ? turf.distance([a.lon, a.lat], [b.lon, b.lat]) : null;
        const pop = openClickCard(e.lngLat, card(`${p.from_node} — ${p.to_node}`, `Transmission line${kv ? ` · ${kv}kV` : ""}`,
          `<p class="nga-card-desc">${esc(lineWhat(p))}</p>` +
          row("Status", chip(statusLabelOf(p.status), STATUS_COLOR[p.status] || "#888")) +
          row("Line length", fmtKm(p.km)) +
          (straight != null && Math.abs(straight - Number(p.km)) > 0.05 * straight ? row("Straight-line", fmtKm(straight)) : "") +
          row("From", esc(p.from_node)) + row("To", esc(p.to_node)) +
          row("Drawn from", p.traced === true || p.traced === "true" ? "TCN map trace" : "Straight link (route not traced)") +
          (loops.length ? `<p class="nga-card-section">TCN loop along this line</p>` + loops.map(l =>
            `<button type="button" class="nga-card-btn" data-loop="${esc(l.id)}">${chip(`${loopNum(l)}: ${l.name}`, l.color)}</button>`).join("") : "")));
        clickKey = hit.key;
        pop.getElement().querySelectorAll("[data-loop]").forEach(btn => btn.addEventListener("click", () => {
          const l = TCN_LOOPS.find(x => x.id === btn.dataset.loop);
          if (l) showLoop(l, e.lngLat, true);
        }));
        setSelectedFeature({ name: `${p.from_node} — ${p.to_node}`, type: "TCN Transmission Line", rows: [
          ["Status", statusLabelOf(p.status)], ["Length", fmtKm(p.km)], ...(kv ? [["Voltage", `${kv}kV`]] : []),
          ...(loops.length ? [["Runs along", loops.map(loopNum).join(", ")]] : []),
        ] });
        return;
      }

      showLoop(hit.loop, e.lngLat, false);
    });

    // Loop card: highlights the loop (dims the others); clicking the same loop
    // again clears it. Also opened from a line card's "loop along this line" button.
    function showLoop(loop, lngLat, fromButton) {
      const p = gridLoopFeaturesRef.current.find(f => f.properties.loopId === loop.id)?.properties || {};
      if (!fromButton && loop.id === loopSelectedId) { loopSelectedId = null; dimLoops(null); clickPopup?.remove(); clickKey = null; setSelectedFeature(null); return; }
      loopSelectedId = loop.id; dimLoops(loop.id);
      const pct = p.builtKm != null ? Math.round(100 * p.builtKm / Math.max(1, p.builtKm + p.pendingKm)) : null;
      openClickCard(lngLat, card(`${loopNum(loop)}: ${loop.name}`, `TCN 330kV loop · ${loop.status === "ongoing" ? "ongoing" : "existing"}`,
        `<p class="nga-card-desc">${esc(LOOP_WHAT)}${loop.status === "ongoing" ? " This ring is still being built, so it isn't used for routing yet." : ""}</p>` +
        row("Status", loop.status === "ongoing" ? "Ongoing (not yet routable)" : "Existing 330kV") +
        row("Stations", String(loop.nodes.length - 1)) +
        (pct != null ? row("Built (existing lines)", fmtKm(p.builtKm)) + row("Not yet built", fmtKm(p.pendingKm)) +
          `<div class="nga-card-bar"><i style="width:${pct}%;background:${esc(loop.color)}"></i></div>` + row("Complete", `${pct}%`) : "") +
        `<p class="nga-card-section">Route</p><p class="nga-card-route">${esc(loop.nodes.join(" → "))}</p>` +
        `<p class="nga-card-hint">Click the loop again to clear the highlight</p>`));
      clickKey = `loop:${loop.id}`;
      setSelectedFeature({
        name: loop.name, type: `TCN Loop — ${loop.status === "ongoing" ? "Ongoing" : "Existing"}`,
        rows: [
          ["Status", loop.status === "ongoing" ? "Ongoing (not yet routable)" : "Existing 330kV"],
          ["Stations", String(loop.nodes.length - 1)], ["Route", loop.nodes.join(" → ")],
          ...(pct != null ? [["Built (existing lines)", fmtKm(p.builtKm)], ["Not yet built", fmtKm(p.pendingKm)], ["Complete", `${pct}%`]] : []),
        ],
      });
    }
  }
