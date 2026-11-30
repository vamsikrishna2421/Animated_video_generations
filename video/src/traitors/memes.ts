import { Ctx, clamp, seg, easeOut } from "../reel/loop/crayon";
import { drawAvatar, AvatarSpec, Mood } from "./avatar";

// AI Traitors, the meme layer (traitors/episodes/MEME_STYLE.md): reaction stickers of our own avatars with props,
// burst backgrounds, Impact-style captions (Anton), and the overlays (ghost, counter, roast-round bell, sticker).
// Everything is drawn here; no film frames, no real faces.
export const MEME_FONT = (s: number) => `400 ${s}px Anton, Impact, "Noto Color Emoji", "Noto Sans Telugu", sans-serif`;
const W0 = 1080;

export const burst = (c: Ctx, W: number, H: number, f: number, a = "#facc15", b = "#f97316") => {
  c.fillStyle = b; c.fillRect(0, 0, W, H);
  c.save(); c.translate(W / 2, H * 0.45); c.rotate(f * 0.01);
  for (let i = 0; i < 24; i++) { c.fillStyle = i % 2 ? a : b; c.beginPath(); c.moveTo(0, 0); c.arc(0, 0, 2000, (i / 24) * Math.PI * 2, ((i + 1) / 24) * Math.PI * 2); c.closePath(); c.fill(); }
  c.restore();
};

const wrapW = (c: Ctx, t: string, max: number) => {
  const out: string[] = []; let cur = "";
  t.split(/\s+/).forEach((w) => { const n = cur ? cur + " " + w : w; if (c.measureText(n).width > max && cur) { out.push(cur); cur = w; } else cur = n; });
  if (cur) out.push(cur); return out;
};

/** TOP / BOTTOM meme text: white Anton, thick black outline, upper case. */
export const memeText = (c: Ctx, t: string, y: number, size = 104, max = 980, col = "#fff") => {
  if (!t) return;
  let s = size; c.font = MEME_FONT(s); let lines = wrapW(c, t.toUpperCase(), max);
  while (lines.length > 3 && s > 50) { s -= 6; c.font = MEME_FONT(s); lines = wrapW(c, t.toUpperCase(), max); }
  c.save(); c.textAlign = "center"; c.lineJoin = "round";
  lines.forEach((l, i) => { const yy = y + i * s * 1.05; c.lineWidth = s * 0.16; c.strokeStyle = "#000"; c.strokeText(l, W0 / 2, yy); c.fillStyle = col; c.fillText(l, W0 / 2, yy); });
  c.restore();
  return lines.length * s * 1.05;
};

export type Prop = "sunglasses" | "tears" | "sweat" | "question" | "ghost" | "fire" | "none" | undefined;

/** A reaction sticker: the avatar with a white sticker outline, an expression and a prop. */
export const sticker = (c: Ctx, a: AvatarSpec, x: number, y: number, s: number, mood: Mood, prop: Prop, f: number, r?: () => number) => {
  c.save();
  // white sticker outline: the head and shoulders drawn slightly larger in white first
  c.save(); c.translate(x, y); c.scale(s, s); c.fillStyle = "#fff";
  c.beginPath(); c.ellipse(0, 0, 118, 134, 0, 0, 7); c.fill();
  c.beginPath(); c.moveTo(-80, 100); c.quadraticCurveTo(-215, 120, -222, 318); c.lineTo(222, 318); c.quadraticCurveTo(215, 120, 80, 100); c.closePath(); c.fill();
  c.restore();
  if (prop === "ghost") { c.globalAlpha = 0.75; c.filter = "grayscale(0.6) brightness(1.15)"; }
  drawAvatar(c, a, x, y, s, mood, r);
  c.filter = "none"; c.globalAlpha = 1;
  c.translate(x, y); c.scale(s, s);
  if (prop === "sunglasses") {   // "thug" shades, dropping in
    const dy = -60 * (1 - easeOut(clamp(f / 8)));
    c.fillStyle = "#0a0a0a"; c.fillRect(-82, -22 + dy, 164, 14);
    [-38, 38].forEach((ex) => { c.beginPath(); c.roundRect(ex - 34, -20 + dy, 68, 40, 10); c.fill(); });
    c.fillStyle = "rgba(255,255,255,0.5)"; [-38, 38].forEach((ex) => c.fillRect(ex - 24, -14 + dy, 14, 6));
  } else if (prop === "tears") {
    c.fillStyle = "#38bdf8"; [-38, 38].forEach((ex, q) => { const k = ((f * 3 + q * 20) % 60); c.beginPath(); c.ellipse(ex + (q ? 6 : -6), 10 + k, 9, 14, 0, 0, 7); c.fill(); });
  } else if (prop === "sweat") {
    c.fillStyle = "#7dd3fc"; c.beginPath(); c.moveTo(78, -96); c.quadraticCurveTo(100, -60, 78, -52); c.quadraticCurveTo(58, -60, 78, -96); c.fill();
  } else if (prop === "question") {
    c.font = "900 90px Arial"; c.fillStyle = "#111"; c.textAlign = "center";
    ["?", "?", "?"].forEach((q, i) => c.fillText(q, -90 + i * 90, -150 - 14 * Math.sin(f / 4 + i)));
  } else if (prop === "fire") {
    c.font = '90px "Noto Color Emoji"'; c.textAlign = "center"; c.fillText("🔥", -140, -110); c.fillText("🔥", 140, -110);
  }
  c.restore();
};

/** A punch beat: burst background, the sticker smashing in, TOP and BOTTOM text. */
export const punchBeat = (c: Ctx, W: number, H: number, f: number, lf: number, a: AvatarSpec | undefined, mood: Mood, prop: Prop, cap: string[] | undefined, r?: () => number, palette: [string, string] = ["#facc15", "#f97316"]) => {
  burst(c, W, H, f, palette[0], palette[1]);
  const z = 1 + 0.6 * (1 - easeOut(clamp(lf / 5)));
  const shake = lf < 8 ? (Math.sin(lf * 3.1) * 14 * (1 - lf / 8)) : 0;
  c.save(); c.translate(W / 2 + shake, 960); c.scale(z, z); c.translate(-W / 2, -960);
  if (a) sticker(c, a, W / 2, 900, 1.6, mood, prop, lf, r);
  c.restore();
  if (cap) { memeText(c, cap[0] ?? "", 330, 104); memeText(c, cap[1] ?? "", 1470, 96); }
};

/** Overlays drawn on top of a scene while a line plays. */
export const overlay = (c: Ctx, o: { type: string; who?: string; cap?: string[] | string; n?: number; at?: number }, lf: number, av: (id?: string) => AvatarSpec | undefined, r?: () => number, oy = 480) => {
  const at = o.at ?? 20; const k = seg(lf, at, at + 10); if (k <= 0) return;
  const cap = Array.isArray(o.cap) ? o.cap.join(" ") : o.cap ?? "";
  c.save(); c.globalAlpha = clamp(k * 2);
  if (o.type === "ghost") {   // the murdered player floats in, see-through, with a speech bubble
    const a = av(o.who); const x = 880, y = 820 + Math.sin(lf / 6) * 14;
    if (a) { c.save(); c.globalAlpha = 0.55 * clamp(k * 2); c.filter = "grayscale(0.8) brightness(1.3) hue-rotate(160deg)"; drawAvatar(c, a, x, y, 0.55, "sad", r); c.restore(); }
    c.font = MEME_FONT(44); const lines = wrapW(c, cap, 520);
    const bw = 560, bh = 30 + lines.length * 52, bx = 480, by = 660 - bh;
    c.fillStyle = "#fff"; c.beginPath(); c.roundRect(bx, by, bw, bh, 24); c.fill();
    c.beginPath(); c.moveTo(bx + bw - 140, by + bh); c.lineTo(bx + bw - 110, by + bh + 50); c.lineTo(bx + bw - 90, by + bh); c.fill();
    c.fillStyle = "#111"; c.textAlign = "center"; lines.forEach((l, i) => c.fillText(l, bx + bw / 2, by + 58 + i * 52));
  } else if (o.type === "counter" || o.type === "bell" || o.type === "tag") {
    const z = 1 + 0.4 * (1 - easeOut(clamp((lf - at) / 6)));
    c.translate(W0 / 2, oy); c.scale(z, z); c.rotate(-0.03);
    let fs = 58; c.font = MEME_FONT(fs); while (c.measureText(cap.toUpperCase()).width > 960 && fs > 30) { fs -= 2; c.font = MEME_FONT(fs); }   // never past the screen edge
    const w = c.measureText(cap.toUpperCase()).width + 60;
    c.fillStyle = o.type === "bell" ? "#dc2626" : o.type === "counter" ? "#111827" : "#7c3aed";
    c.beginPath(); c.roundRect(-w / 2, -fs - 4, w, fs * 1.45, 16); c.fill(); c.strokeStyle = "#fff"; c.lineWidth = 5; c.stroke();
    c.fillStyle = "#fff"; c.textAlign = "center"; c.fillText(cap.toUpperCase(), 0, 0);
  } else if (o.type === "sticker") {
    const a = av(o.who); if (a) sticker(c, a, 880, 560, 0.5, "shock", "question", lf - at, r);
    if (cap) { c.font = MEME_FONT(48); c.fillStyle = "#fff"; c.lineWidth = 8; c.strokeStyle = "#000"; c.textAlign = "center"; c.strokeText(cap.toUpperCase(), 820, 760); c.fillText(cap.toUpperCase(), 820, 760); }
  }
  c.restore(); c.textAlign = "left";
};
