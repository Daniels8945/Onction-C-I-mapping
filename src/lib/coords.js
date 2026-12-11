// Coordinate input filter: turns whatever a person pastes into { lat, lng }.
//
// Accepts, among others:
//   6.5525336, 3.0995574          (Google Maps "copy coordinates")
//   6.5525336 3.0995574           6.5525N 3.0996E      N6.5525 E3.0996
//   6°33'08.2"N 3°05'58.6"E       (Google Maps / Earth DMS)
//   6° 33' 8.2" N, 3° 5' 58.6" E  6 33 08.2 N 3 05 58.6 E
//   6°33.137'N 3°05.977'E         (degrees + decimal minutes)
//   3°05'58.6"E 6°33'08.2"N       (longitude first, told apart by E/W)
//   -6.5, -3.1  /  6°33'S 3°05'W  (south and west are negative)
//
// Browser copy of server/src/geo/coords.js — keep the two identical.

const NUM = /\d+(?:\.\d+)?/g;

function normalize(s) {
  return String(s ?? "")
    .trim()
    .toUpperCase()
    .replace(/[º˚]/g, "°")
    .replace(/[′’‘´`]/g, "'")
    .replace(/[″“”]|''/g, '"')
    .replace(/^[([{]\s*|\s*[)\]}]$/g, "")
    .replace(/\b(?:LAT(?:ITUDE)?|LO?NG?(?:ITUDE)?)\s*[:=]?/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

// One angle, e.g. 6°33'08.2"N, N 6.5525, -3.0996, 6 33 8.2 S → signed degrees.
// axis "lat" or "lng" rejects a letter from the other axis. null if unreadable.
function angle(part, axis) {
  let s = normalize(part);
  let hemi = null;
  const lead = s.match(/^([NSEW])\s*(?=[-\d])/), trail = s.match(/(?<=[\d°'"\s])([NSEW])$/);
  if (lead) { hemi = lead[1]; s = s.slice(1).trim(); }
  else if (trail) { hemi = trail[1]; s = s.slice(0, -1).trim(); }
  if (hemi && axis && (axis === "lat") !== "NS".includes(hemi)) return null;

  const neg = s.startsWith("-");
  if (neg) s = s.slice(1).trim();
  if (neg && hemi) return null;                         // "-6°N": contradictory
  if (!/^[\d.°'"\s]+$/.test(s)) return null;            // stray characters

  const nums = s.match(NUM) || [];
  if (!nums.length || nums.length > 3) return null;
  const [d, m = 0, sec = 0] = nums.map(Number);
  if (nums.length > 1 && (!Number.isInteger(d) || m >= 60 || sec >= 60)) return null;
  if (nums.length > 2 && !Number.isInteger(m)) return null;

  const v = (d + m / 60 + sec / 3600) * (neg || hemi === "S" || hemi === "W" ? -1 : 1);
  const max = (axis === "lng" || hemi === "E" || hemi === "W") ? 180 : axis === "lat" || hemi === "N" || hemi === "S" ? 90 : 180;
  return Number.isFinite(v) && Math.abs(v) <= max ? { value: v, hemi } : null;
}

// Split a pasted pair into its two halves, or null.
function halves(s) {
  // Hemisphere letters mark the boundary: trailing ("…N …E") or leading ("N… E…").
  let m = s.match(/^(.+?[NSEW])[\s,;/]+(.+[NSEW])$/);
  if (m && /[NSEW]$/.test(m[1]) && /\d/.test(m[2])) return [m[1], m[2]];
  m = s.match(/^([NSEW].+?)[\s,;/]+([NSEW].+)$/);
  if (m) return [m[1], m[2]];
  // An explicit separator.
  for (const sep of [";", ",", "/"]) {
    const p = s.split(sep);
    if (p.length === 2) return p;
  }
  // DMS with symbols but only spaces between: split after the first angle's last symbol.
  m = s.match(/^(-?[\d.]+\s*°(?:\s*[\d.]+\s*')?(?:\s*[\d.]+\s*")?)\s+(-?\d.*)$/);
  if (m) return [m[1], m[2]];
  // Bare numbers separated by spaces: 2 (decimal), 4 (deg min), 6 (deg min sec).
  const t = s.split(" ");
  if (t.every(x => /^-?\d+(?:\.\d+)?$/.test(x)) && [2, 4, 6].includes(t.length)) {
    return [t.slice(0, t.length / 2).join(" "), t.slice(t.length / 2).join(" ")];
  }
  return null;
}

/** Parse a pasted coordinate pair. Returns { lat, lng } or null. */
export function parseCoordinates(input) {
  const s = normalize(input);
  if (!s || !/\d/.test(s)) return null;
  const h = halves(s);
  if (!h) return null;
  const a = angle(h[0]), b = angle(h[1]);
  if (!a || !b) return null;
  // Longitude written first ("3°05'E 6°33'N"); then each letter must suit its axis.
  const isLng = x => x.hemi === "E" || x.hemi === "W", isLat = x => x.hemi === "N" || x.hemi === "S";
  const [la, ln] = isLng(a) || isLat(b) ? [b, a] : [a, b];
  if (isLng(la) || isLat(ln)) return null;                 // "6N 3S", "3E 6E"
  const lat = la.value, lng = ln.value;
  if (Math.abs(lat) > 90 || Math.abs(lng) > 180) return null;
  return { lat, lng };
}

/** Parse one latitude or longitude field (decimal or DMS). Returns a number or null. */
export function parseAngle(input, axis) {
  const r = angle(input, axis);
  return r ? r.value : null;
}
