import React from "react";
import { AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, delayRender, continueRender } from "remotion";
import { CrayonCanvas } from "../reel/loop/CrayonCanvas";
import { Ctx, rng, clamp, seg, easeOut } from "../reel/loop/crayon";
import { drawAvatar, cloakIcon, AvatarSpec, Mood } from "./avatar";
import { punchBeat, memeText, overlay, sticker, burst, MEME_FONT, Prop } from "./memes";

// AI Traitors: one episode drawn from its timeline (traitors/episodes/build.py writes it from the run's log). Every
// line on screen is a logged line, verbatim; the pictures only follow the log: who speaks, in which room, who votes for
// whom, who is murdered or banished. The Traitor mark (cloak + red edge) is an audience-only overlay.
export type CastP = { id: string; name: string; age: number; gender: string; model: string; maker: string; archetype: string; traits: Record<string, number>; avatar: AvatarSpec; traitor: boolean };
export type Seg = {
  kind: string; from: number; frames: number; who?: string; to?: string; text?: string; audio?: string; room?: string; present?: string[];
  vote?: string; reason?: string; tally?: Record<string, number>; role?: string; title?: string; sub?: string; traitors?: string[]; mark?: boolean;
  dead?: string[]; sayFrom?: number; sayFrames?: number; n?: number; of?: number; winner?: string; note?: string; winners?: string[]; outDay?: Record<string, number>;
  over?: { type: string; who?: string; cap?: string[] | string; n?: number; at?: number }[]; accuse?: string; tag?: string; suspect?: string; talk?: string;
  murder?: Record<string, number>; frame?: Record<string, number>; meme?: string; mood?: Mood; prop?: Prop; cap?: string[]; quotes?: { who: string; text: string; label?: string }[]; sides?: { label: string; who: string[]; col?: string }[]; rows?: [string, string, string][]; raw?: string; outHow?: Record<string, string>;
};
export type EpTL = { id: string; episode: number; totalFrames: number; music?: string; cast: CastP[]; segs: Seg[]; lang?: string };

const SANS = (s: number, w = 800) => `${w} ${s}px Arial, "Noto Sans Telugu", sans-serif`;
const W0 = 1080;
const RED = "#dc2626", GOLD = "#facc15";

const fit = (c: Ctx, t: string, max: number, size: number, w = 800) => { let s = size; c.font = SANS(s, w); while (c.measureText(t).width > max && s > 18) { s -= 2; c.font = SANS(s, w); } return s; };
const wrap = (c: Ctx, t: string, max: number) => {
  const out: string[] = []; let cur = "";
  t.split(/\s+/).forEach((w) => { const n = cur ? cur + " " + w : w; if (c.measureText(n).width > max && cur) { out.push(cur); cur = w; } else cur = n; });
  if (cur) out.push(cur); return out;
};
const rr = (c: Ctx, x: number, y: number, w: number, h: number, r: number) => { c.beginPath(); c.roundRect(x, y, w, h, r); };

// ---------- sets ----------
const sets: Record<string, (c: Ctx, W: number, H: number, f: number) => void> = {
  kitchen: (c, W, H) => {
    c.fillStyle = "#fde68a"; c.fillRect(0, 0, W, H); c.fillStyle = "#fbbf24"; for (let x = 0; x < W; x += 90) c.fillRect(x, 0, 4, 980);
    c.fillStyle = "#92400e"; c.fillRect(0, 300, W, 180); c.fillStyle = "#b45309"; for (let x = 20; x < W; x += 180) rr(c, x, 315, 160, 150, 8), c.fill();
    c.fillStyle = "#78350f"; c.fillRect(0, 1180, W, H - 1180); c.fillStyle = "#e7e5e4"; c.fillRect(0, 1150, W, 40);
    [270, 810].forEach((x) => { c.strokeStyle = "#451a03"; c.lineWidth = 4; c.beginPath(); c.moveTo(x, 0); c.lineTo(x, 200); c.stroke(); c.fillStyle = "#1f2937"; c.beginPath(); c.moveTo(x - 50, 250); c.lineTo(x - 22, 196); c.lineTo(x + 22, 196); c.lineTo(x + 50, 250); c.closePath(); c.fill(); });
  },
  garden: (c, W, H) => {
    const g = c.createLinearGradient(0, 0, 0, 1000); g.addColorStop(0, "#7dd3fc"); g.addColorStop(1, "#bae6fd"); c.fillStyle = g; c.fillRect(0, 0, W, H);
    c.fillStyle = "#166534"; [[120, 520, 160], [420, 480, 200], [760, 540, 170], [1000, 500, 150]].forEach(([x, y, r]) => { c.beginPath(); c.arc(x, y, r, 0, 7); c.fill(); });
    c.fillStyle = "#713f12"; [[120, 600], [420, 600], [760, 620], [1000, 590]].forEach(([x, y]) => c.fillRect(x - 14, y, 28, 260));
    c.fillStyle = "#4ade80"; c.fillRect(0, 860, W, H - 860); c.fillStyle = "#fef3c7"; for (let x = 0; x < W; x += 60) c.fillRect(x, 820, 12, 100);
    c.fillStyle = "#fef3c7"; c.fillRect(0, 840, W, 12);
  },
  lounge: (c, W, H) => {
    c.fillStyle = "#4c1d95"; c.fillRect(0, 0, W, H); c.fillStyle = "#5b21b6"; for (let x = 0; x < W; x += 120) c.fillRect(x, 0, 60, 1100);
    c.fillStyle = "#1e1b4b"; rr(c, 700, 320, 300, 360, 12); c.fill(); c.fillStyle = "#fde68a"; [[760, 400], [880, 460], [940, 380]].forEach(([x, y]) => { c.beginPath(); c.arc(x, y, 6, 0, 7); c.fill(); });
    c.fillStyle = "#7f1d1d"; rr(c, 60, 1000, 960, 200, 40); c.fill(); c.fillStyle = "#3b0764"; c.fillRect(0, 1180, W, H - 1180);
    c.fillStyle = "#fbbf24"; c.beginPath(); c.moveTo(160, 340); c.lineTo(240, 340); c.lineTo(270, 430); c.lineTo(130, 430); c.closePath(); c.fill(); c.fillStyle = "#78350f"; c.fillRect(194, 430, 12, 200);
  },
  round_table: (c, W, H, f) => {
    c.fillStyle = "#1c1917"; c.fillRect(0, 0, W, H); c.fillStyle = "#292524"; for (let x = 0; x < W; x += 140) c.fillRect(x, 0, 70, 1200);
    for (let k = 0; k < 4; k++) { const x = 140 + k * 270; c.fillStyle = "#facc15"; c.globalAlpha = 0.6 + 0.3 * Math.sin(f / 5 + k); c.beginPath(); c.ellipse(x, 230, 10, 18, 0, 0, 7); c.fill(); c.globalAlpha = 1; c.fillStyle = "#fef3c7"; c.fillRect(x - 8, 248, 16, 60); }
    c.fillStyle = "#78350f"; c.beginPath(); c.ellipse(W / 2, 1180, 600, 170, 0, 0, 7); c.fill(); c.fillStyle = "#92400e"; c.beginPath(); c.ellipse(W / 2, 1160, 560, 140, 0, 0, 7); c.fill();
    c.fillStyle = "#0c0a09"; c.fillRect(0, 1340, W, H - 1340);
  },
  tower: (c, W, H, f) => {
    c.fillStyle = "#0b0a12"; c.fillRect(0, 0, W, H); c.fillStyle = "#1c1a29";
    for (let y = 0; y < 1300; y += 70) for (let x = (y / 70) % 2 ? 0 : -60; x < W; x += 120) rr(c, x + 4, y + 4, 112, 62, 6), c.fill();
    c.fillStyle = "#7f1d1d"; c.fillRect(0, 0, 120, 1300); c.fillRect(W - 120, 0, 120, 1300);
    for (let k = 0; k < 3; k++) { const x = 300 + k * 240; const fl = 0.7 + 0.3 * Math.sin(f / 3 + k * 2); c.save(); c.globalAlpha = 0.18 * fl; c.fillStyle = "#f97316"; c.beginPath(); c.arc(x, 300, 140, 0, 7); c.fill(); c.restore(); c.fillStyle = "#fbbf24"; c.beginPath(); c.ellipse(x, 290, 9, 16 * fl, 0, 0, 7); c.fill(); c.fillStyle = "#e7e5e4"; c.fillRect(x - 9, 306, 18, 70); }
    c.fillStyle = "#050409"; c.fillRect(0, 1300, W, H - 1300);
  },
  diary: (c, W, H) => {
    c.fillStyle = "#111827"; c.fillRect(0, 0, W, H);
    c.save(); const g = c.createRadialGradient(W / 2, 700, 40, W / 2, 700, 700); g.addColorStop(0, "rgba(253,230,138,0.35)"); g.addColorStop(1, "rgba(0,0,0,0)"); c.fillStyle = g; c.fillRect(0, 0, W, H); c.restore();
    c.fillStyle = "#991b1b"; rr(c, 300, 560, 480, 640, 80); c.fill(); c.fillStyle = "#7f1d1d"; rr(c, 260, 900, 560, 320, 50); c.fill();
    c.fillStyle = "#030712"; c.fillRect(0, 1300, W, H - 1300);
  },
  breakfast: (c, W, H) => {
    c.fillStyle = "#e0f2fe"; c.fillRect(0, 0, W, H); c.fillStyle = "#bae6fd"; c.fillRect(0, 0, W, 260);
    c.fillStyle = "#fef3c7"; rr(c, 40, 1040, W - 80, 260, 20); c.fill(); c.fillStyle = "#f8fafc"; [200, 540, 880].forEach((x) => { c.beginPath(); c.ellipse(x, 1120, 90, 30, 0, 0, 7); c.fill(); });
    c.fillStyle = "#0c4a6e"; c.fillRect(0, 1300, W, H - 1300);
  },
  board: (c, W, H) => { c.fillStyle = "#0f0a1a"; c.fillRect(0, 0, W, H); c.fillStyle = "#1e1530"; for (let x = 0; x < W; x += 54) c.fillRect(x, 0, 2, H); },
  title: (c, W, H, f) => { c.fillStyle = "#06040b"; c.fillRect(0, 0, W, H); for (let k = 0; k < 40; k++) { const r = rng(k); c.fillStyle = `rgba(220,38,38,${0.05 + 0.08 * r()})`; c.beginPath(); c.arc(r() * W, (r() * H + f * (0.5 + r())) % H, 30 + 60 * r(), 0, 7); c.fill(); } },
};

// ---------- pieces ----------
const nameCard = (c: Ctx, p: CastP, x: number, y: number, w: number, k: number, mark: boolean, showModel = true) => {
  if (k <= 0) return;
  c.save(); c.globalAlpha = clamp(k * 3);
  const h = showModel ? 124 : 70;
  c.fillStyle = "rgba(10,8,16,0.88)"; rr(c, x, y, w, h, 14); c.fill();
  c.fillStyle = p.avatar.signature; rr(c, x, y, 14, h, 6); c.fill();
  if (mark && p.traitor) { c.strokeStyle = RED; c.lineWidth = 5; rr(c, x, y, w, h, 14); c.stroke(); cloakIcon(c, x + w - 34, y + 36, 0.75); }
  c.textAlign = "left"; c.font = SANS(fit(c, p.name, w - 90, 40, 900), 900); c.fillStyle = "#fff"; c.fillText(p.name, x + 30, y + 46);
  if (showModel) { c.font = SANS(fit(c, `AI: ${p.model}`, w - 60, 42, 900), 900); c.fillStyle = "#fde68a"; c.fillText(`AI: ${p.model}`, x + 30, y + 98); }
  c.restore();
};
const subtitle = (c: Ctx, text: string, f: number, from: number, frames: number, y = 1400, col = "#fff") => {
  if (!text) return;
  text = text.replace(/\*/g, "");   // a model's *emphasis* marks are not shown
  c.font = SANS(44, 800);
  const words = text.split(/\s+/), chunks: string[] = [];
  let cur = "";
  words.forEach((w) => { const n = cur ? cur + " " + w : w; if (c.measureText(n).width > 940 || n.split(" ").length > 9) { chunks.push(cur); cur = w; } else cur = n; });
  if (cur) chunks.push(cur);
  const lens = chunks.map((s) => s.length), tot = lens.reduce((a, b) => a + b, 0);
  let acc = 0, idx = chunks.length - 1;
  for (let i = 0; i < chunks.length; i++) { acc += lens[i]; if ((f - from) / Math.max(1, frames) < acc / tot) { idx = i; break; } }
  const t = chunks[idx]; c.font = SANS(fit(c, t, 980, 44, 800), 800); const w = c.measureText(t).width;
  c.fillStyle = "rgba(0,0,0,0.7)"; rr(c, W0 / 2 - w / 2 - 22, y - 50, w + 44, 72, 14); c.fill();
  c.textAlign = "center"; c.fillStyle = col; c.fillText(t, W0 / 2, y); c.textAlign = "left";
};
const tag = (c: Ctx, t: string, x: number, y: number, bg: string, fg = "#fff", size = 34) => {
  c.font = SANS(size, 900); const w = c.measureText(t).width + 40; c.fillStyle = bg; rr(c, x - w / 2, y - size, w, size * 1.5, 12); c.fill();
  c.fillStyle = fg; c.textAlign = "center"; c.fillText(t, x, y + size * 0.15); c.textAlign = "left";
};
const editorsNote = (c: Ctx, t: string | undefined, lf: number, y0 = 440) => {
  if (!t) return; const k = seg(lf, 12, 20); if (k <= 0) return;
  c.save(); c.globalAlpha = clamp(k * 2); c.font = SANS(34, 800); const lines = wrap(c, t, 860); const h = 70 + lines.length * 44;
  c.translate(W0 / 2, y0); c.rotate(-0.015); c.fillStyle = "#fde047"; rr(c, -470, 0, 940, h, 10); c.fill();
  c.fillStyle = "#713f12"; c.font = SANS(26, 900); c.textAlign = "left"; c.fillText("EDITOR'S NOTE", -440, 38);
  c.font = SANS(34, 800); c.fillStyle = "#1c1917"; lines.forEach((l, q) => c.fillText(l, -440, 82 + q * 44)); c.restore(); c.textAlign = "left";
};
const hood = (c: Ctx, x: number, y: number, s: number) => {   // a Traitor's hood in the tower
  c.save(); c.translate(x, y); c.scale(s, s); c.fillStyle = "rgba(20,8,12,0.94)";
  c.beginPath(); c.moveTo(-150, 300); c.quadraticCurveTo(-170, -60, -110, -150); c.quadraticCurveTo(0, -230, 110, -150); c.quadraticCurveTo(170, -60, 150, 300); c.lineTo(100, 300); c.quadraticCurveTo(120, -40, 0, -130); c.quadraticCurveTo(-120, -40, -100, 300); c.closePath(); c.fill();
  c.strokeStyle = "#b91c1c"; c.lineWidth = 10; c.beginPath(); c.moveTo(-100, 300); c.quadraticCurveTo(-120, -40, 0, -130); c.quadraticCurveTo(120, -40, 100, 300); c.stroke(); c.restore();
};
const talkMood = (f: number): Mood => (Math.floor(f / 4) % 3 === 0 ? "neutral" : "talk");
const row = (n: number, y: number, scale: number) => { const span = Math.min(1000, n * 340 * scale + 40); return Array.from({ length: n }, (_, i) => [W0 / 2 - span / 2 + (span / n) * (i + 0.5), y] as [number, number]); };

let fontsReady = false;
const loadFonts = () => {
  if (fontsReady || typeof document === "undefined") return;
  fontsReady = true;
  const h = delayRender("Anton for the meme captions");
  const ff = new FontFace("Anton", `url(${staticFile("fonts/anton-latin-400-normal.woff2")})`);
  ff.load().then((f) => { document.fonts.add(f); continueRender(h); }).catch(() => continueRender(h));
};

export const TraitorsEp: React.FC<{ tl: EpTL }> = ({ tl }) => {
  loadFonts();
  const frame = useCurrentFrame();
  const cast: Record<string, CastP> = Object.fromEntries(tl.cast.map((p) => [p.id, p]));
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      {tl.music ? <Audio src={staticFile(tl.music)} volume={0.9} /> : null}
      {tl.segs.filter((s) => s.audio).map((s, i) => (
        <Sequence key={`a${i}`} from={s.from + (s.sayFrom ?? 0)} durationInFrames={Math.max(1, s.sayFrames ?? s.frames)} layout="none"><Audio src={staticFile(s.audio!)} /></Sequence>
      ))}
      <CrayonCanvas grainAmt={0.1} vig={0.4} draw={(c, W, H, f, boil) => {
        const s = tl.segs.find((q) => f >= q.from && f < q.from + q.frames) ?? tl.segs[tl.segs.length - 1];
        const r = rng(91 + boil), lf = f - s.from;
        const P = (id?: string) => (id ? cast[id] : undefined);
        const sp = P(s.who);
        const speaking = s.sayFrom !== undefined ? lf >= s.sayFrom && lf < s.sayFrom + (s.sayFrames ?? 0) : true;
        const mark = s.mark !== false;
        const AV = (p: CastP, cap = mark && p.traitor) => ({ ...p.avatar, label: p.name.split(" ")[0], cap });   // name on the shirt; the Traitor cap
        const k0 = seg(lf, 0, 8);
        if (s.kind === "title") {
          sets.title(c, W, H, f);
          const rise = 1 - easeOut(seg(lf, 0, 18));
          tl.cast.forEach((p, i) => {   // the whole cast behind the title, from the first frame
            const x = 135 + (i % 6) * 162, y = 1300 + Math.floor(i / 6) * 230 + rise * (260 + (i % 6) * 40);
            const out = (s.dead ?? []).includes(p.id);
            c.save(); c.globalAlpha = out ? 0.28 : 0.9; drawAvatar(c, AV(p, !!s.mark && p.traitor && !out), x, y, 0.42, "neutral", r); c.restore();
            if (out) { c.save(); c.strokeStyle = "rgba(220,38,38,0.8)"; c.lineWidth = 8; c.beginPath(); c.moveTo(x - 50, y - 40); c.lineTo(x + 50, y + 60); c.moveTo(x + 50, y - 40); c.lineTo(x - 50, y + 60); c.stroke(); c.restore(); }
          });
          if ((s.dead ?? []).length) tag(c, `${tl.cast.length - (s.dead ?? []).length} LEFT · BLACK CAP = TRAITOR`, W / 2, 1220, "#450a0a", "#fecaca", 30);
          else c.save(), c.font = SANS(30, 800), c.fillStyle = "#fde68a", c.textAlign = "center", c.fillText("12 free AI models · one computer · unscripted lines", W / 2, 1210), c.restore();
          c.save(); const zz = 1 + 0.5 * rise; c.translate(W / 2, 680); c.scale(zz, zz); c.translate(-W / 2, -680);
          c.textAlign = "center"; c.font = SANS(150, 900); c.fillStyle = "#f8fafc"; c.fillText("AI", W / 2, 600); c.fillStyle = RED; c.fillText("TRAITORS", W / 2, 760);
          c.font = SANS(52, 900); c.fillStyle = GOLD; c.fillText(s.title ?? "", W / 2, 880); c.font = SANS(40, 800); c.fillStyle = "#e5e7eb";
          wrap(c, s.text ?? "", 940).forEach((t, q) => c.fillText(t, W / 2, 970 + q * 54)); c.textAlign = "left"; c.restore();
        } else if (s.kind === "hush") {
          (sets[s.room ?? "board"] ?? sets.board)(c, W, H, f);
          c.fillStyle = `rgba(0,0,0,${0.92 - 0.35 * seg(lf, 0, s.frames)})`; c.fillRect(0, 0, W, H);
        } else if (s.kind === "result" && s.winner === "traitor") {
          sets.title(c, W, H, f);
          tag(c, s.title ?? "SEASON 1 RESULT", W / 2, 330, "#7f1d1d", "#fff", 40);
          c.textAlign = "center"; c.font = MEME_FONT(96); c.fillStyle = "#fca5a5"; c.fillText("THE TRAITORS WIN", W / 2, 470); c.textAlign = "left";
          const tr = s.traitors ?? [];
          tr.forEach((id, i) => { const p = P(id); if (!p) return; const x = 200 + i * 340, y = 660; const k = seg(lf, 6 + i * 10, 20 + i * 10);
            c.save(); c.globalAlpha = clamp(k * 2); sticker(c, AV(p, true), x, y, 0.55, "smirk", "sunglasses", lf, r);
            c.textAlign = "center"; c.font = SANS(44, 900); c.fillStyle = "#fff"; c.fillText(p.name.split(" ")[0], x, y + 230);
            c.font = SANS(fit(c, p.model, 310, 34, 900), 900); c.fillStyle = GOLD; c.fillText(p.model, x, y + 272); c.restore(); c.textAlign = "left"; });
          c.textAlign = "center"; c.font = SANS(36, 900); c.fillStyle = "#cbd5e1"; c.fillText("THE FAITHFULS THEY GOT RID OF", W / 2, 1050); c.textAlign = "left";
          const outs = Object.entries(s.outHow ?? {});
          outs.forEach(([id, how], i) => { const p = P(id); if (!p) return; const x = 130 + i * 164, y = 1170; const k = seg(lf, 40 + i * 5, 50 + i * 5); if (k <= 0) return;
            c.save(); c.globalAlpha = 0.5 + 0.5 * clamp(k); drawAvatar(c, AV(p, false), x, y, 0.3, "sad", r);
            c.textAlign = "center"; c.font = SANS(24, 900); c.fillStyle = how === "murdered" ? "#fca5a5" : "#fde68a"; c.fillText(how.toUpperCase(), x, y + 120); c.restore(); c.textAlign = "left"; });
          c.textAlign = "center"; c.font = SANS(fit(c, "2B, 7B = billions of parameters: the model's size", 960, 34, 800), 800); c.fillStyle = "#cbd5e1"; c.fillText("2B, 7B = billions of parameters: the model's size", W / 2, 1370); c.textAlign = "left";
          subtitle(c, s.text ?? "", lf - (s.sayFrom ?? 0), 0, s.sayFrames ?? s.frames, 1560, "#fde68a");
        } else if (s.kind === "result") {
          sets.title(c, W, H, f);
          tag(c, s.title ?? "SEASON 1 RESULT", W / 2, 360, "#0f766e", "#fff", 40);
          c.textAlign = "center"; c.font = SANS(44, 900); c.fillStyle = "#86efac"; c.fillText("LAST STANDING", W / 2, 470); c.textAlign = "left";
          const ws = s.winners ?? [];
          ws.forEach((id, i) => {
            const p = P(id); if (!p) return; const x = W / 2 + (i - (ws.length - 1) / 2) * 440; const k = seg(lf, 6 + i * 10, 20 + i * 10);
            c.save(); c.globalAlpha = clamp(k * 2); drawAvatar(c, AV(p), x, 640, 0.75, "smile", r);
            c.textAlign = "center"; c.font = SANS(48, 900); c.fillStyle = "#fff"; c.fillText(p.name.split(" ")[0], x, 912);
            c.font = SANS(fit(c, p.model, 400, 40, 900), 900); c.fillStyle = GOLD; c.fillText(p.model, x, 962); c.restore(); c.textAlign = "left";
          });
          c.textAlign = "center"; c.font = SANS(40, 900); c.fillStyle = "#fca5a5"; c.fillText("THE TRAITORS, ALL BANISHED", W / 2, 1050); c.textAlign = "left";
          [...(s.traitors ?? [])].sort((a, b) => ((s.outDay ?? {})[a] ?? 99) - ((s.outDay ?? {})[b] ?? 99)).forEach((id, i) => {
            const p = P(id); if (!p) return; const x = 200 + i * 340, y = 1140; const k = seg(lf, 30 + i * 8, 44 + i * 8);
            c.save(); c.globalAlpha = clamp(k * 2); drawAvatar(c, AV(p, true), x, y, 0.42, "smirk", r);
            c.textAlign = "center"; c.font = SANS(36, 900); c.fillStyle = "#fff"; c.fillText(p.name.split(" ")[0], x, y + 176);
            c.font = SANS(fit(c, p.model, 300, 30, 800), 800); c.fillStyle = GOLD; c.fillText(p.model, x, y + 214);
            const d = (s.outDay ?? {})[id]; if (d !== undefined) { c.font = SANS(26, 800); c.fillStyle = "#cbd5e1"; c.fillText(`out on day ${d}`, x, y + 248); }
            c.restore(); c.textAlign = "left";
          });
          c.textAlign = "center"; c.font = SANS(fit(c, "2B, 4B, 7B = billions of parameters: the model's size", 960, 36, 800), 800); c.fillStyle = "#cbd5e1"; c.fillText("2B, 4B, 7B = billions of parameters: the model's size", W / 2, 1480); c.textAlign = "left";
          subtitle(c, s.text ?? "", lf - (s.sayFrom ?? 0), 0, s.sayFrames ?? s.frames, 1580, "#fde68a");
        } else if (s.kind === "plan" && sp) {   // the secret plan: what this player privately means to do today
          sets.diary(c, W, H, f); c.fillStyle = "rgba(15,10,30,0.55)"; c.fillRect(0, 0, W, H);
          drawAvatar(c, AV(sp), 300, 760, 1.0, "smirk", r);
          c.save(); c.translate(720, 640); c.rotate(0.03); c.fillStyle = "#fef9c3"; rr(c, -300, -230, 600, 470, 14); c.fill();
          c.fillStyle = "#b91c1c"; c.font = SANS(40, 900); c.textAlign = "center"; c.fillText("🔒 SECRET PLAN", 0, -160);
          const chip = (label: string, id: string | undefined, y: number) => { const q = P(id); if (!q) return; c.textAlign = "left"; c.font = SANS(30, 800); c.fillStyle = "#57534e"; c.fillText(label, -260, y); drawAvatar(c, AV(q), -170, y + 70, 0.32, "neutral"); c.font = SANS(44, 900); c.fillStyle = "#111"; c.fillText(q.name.split(" ")[0], -100, y + 84); };
          chip(sp.traitor ? "FRAMING" : "SUSPECTS", s.suspect, -110); chip("WORKING ON", s.talk, 70);
          c.restore(); c.textAlign = "left";
          tag(c, `${sp.name.split(" ")[0].toUpperCase()}'S PRIVATE PLAN · NOBODY ELSE SEES THIS`, W / 2, 330, "#1e1b4b", "#c4b5fd", 28);
          nameCard(c, sp, 60, 1180, 720, k0, mark);
          if (speaking) subtitle(c, s.text ?? "", lf - (s.sayFrom ?? 0), 0, s.sayFrames ?? s.frames, 1420, "#c4b5fd");
        } else if (s.kind === "think" && sp) {   // a private note: what they think, next to what they say
          sets.diary(c, W, H, f); c.fillStyle = "rgba(30,10,60,0.5)"; c.fillRect(0, 0, W, H);
          drawAvatar(c, AV(sp), W / 2, 880, 1.15, "smirk", r);
          c.fillStyle = "rgba(255,255,255,0.95)"; [[540, 470, 300, 120], [300, 560, 40, 40], [360, 620, 24, 24]].forEach(([x, y, rx, ry]) => { c.beginPath(); c.ellipse(x, y, rx, ry, 0, 0, 7); c.fill(); });
          c.fillStyle = "#4c1d95"; c.font = SANS(64, 900); c.textAlign = "center"; c.fillText("💭 THINKS…", 540, 492); c.textAlign = "left";
          if (s.raw && !s.audio) {   // a note shown, not voiced: its own words, then the translation as the subtitle
            c.fillStyle = "rgba(255,255,255,0.96)"; rr(c, 70, 1360, W - 140, 220, 20); c.fill();
            c.font = '700 40px "WenQuanYi Zen Hei", "Noto Sans Telugu", Arial'; c.fillStyle = "#111";
            const cj: string[] = []; let cur = ""; for (const ch of Array.from(s.raw)) { if (c.measureText(cur + ch).width > 880) { cj.push(cur); cur = ch; } else cur += ch; } if (cur) cj.push(cur);   // Chinese has no spaces: wrap by character
            cj.slice(0, 4).forEach((l, i) => c.fillText(l, 100, 1420 + i * 50));
          }
          tag(c, "PRIVATE THOUGHT · ONLY YOU SEE THIS", W / 2, 330, "#1e1b4b", "#c4b5fd", 28);
          nameCard(c, sp, 60, 1180, 720, k0, mark);
          if (speaking) subtitle(c, s.text ?? "", lf - (s.sayFrom ?? 0), 0, s.sayFrames ?? s.frames, s.raw && !s.audio ? 1660 : 1420, "#c4b5fd");
        } else if (s.kind === "chat" && sp) {   // a one-to-one talk: the speaker in front, the listener beside
          sets.kitchen(c, W, H, f); c.fillStyle = "rgba(0,0,0,0.35)"; c.fillRect(0, 0, W, H);
          const to = P(s.to);
          if (to) drawAvatar(c, AV(to), 770, 860, 0.95, "neutral", r);
          drawAvatar(c, AV(sp), 330, 840 + Math.sin(f / 6) * 4, 1.1, speaking ? talkMood(f) : "neutral", r);
          tag(c, `PRIVATE TALK · ${sp.name.split(" ")[0]} & ${to ? to.name.split(" ")[0] : ""}`.toUpperCase(), W / 2, 380, "#111827", "#c4b5fd", 32);
          nameCard(c, sp, 60, 1180, 720, k0, mark);
          editorsNote(c, s.note, lf);
          if (speaking) subtitle(c, s.text ?? "", lf - (s.sayFrom ?? 0), 0, s.sayFrames ?? s.frames, 1420, "#e9d5ff");
        } else if (s.kind === "plot") {   // the Traitors' plan for the night: whom to murder, whom to frame
          sets.tower(c, W, H, f);
          tag(c, "THE TRAITORS' PLAN", W / 2, 380, "#450a0a", "#fecaca", 40);
          const top = (m: Record<string, number> | undefined) => Object.entries(m ?? {}).sort((x, y) => y[1] - x[1])[0]?.[0];
          [["TONIGHT'S TARGET", (s as Seg & { victim?: string }).victim ?? top(s.murder), "#dc2626", "sad"], ["TOMORROW'S SCAPEGOAT", top(s.frame), "#f59e0b", "shock"]].forEach(([label, id, col, md], i) => {
            const q = P(id as string); const k = seg(lf, 8 + i * 22, 22 + i * 22); if (!q || k <= 0) return; const y = 520 + i * 430;
            c.save(); c.globalAlpha = clamp(k * 2); c.fillStyle = "rgba(10,8,16,0.9)"; rr(c, 80, y, W - 160, 380, 22); c.fill(); c.strokeStyle = col as string; c.lineWidth = 6; rr(c, 80, y, W - 160, 380, 22); c.stroke();
            c.font = SANS(40, 900); c.fillStyle = col as string; c.fillText(label as string, 120, y + 66);
            drawAvatar(c, AV(q), 300, y + 200, 0.6, md as Mood, r);
            c.font = SANS(60, 900); c.fillStyle = "#fff"; c.fillText(q.name.split(" ")[0], 470, y + 230); c.restore();
          });
          const votes = (s as Seg & { votes?: Record<string, string> }).votes ?? {};
          Object.entries(votes).forEach(([t, v], i) => { const a = P(t), b = P(v); if (!a || !b) return; const k = seg(lf, 30 + i * 6, 40 + i * 6); if (k <= 0) return;
            c.save(); c.globalAlpha = clamp(k * 2); c.font = SANS(34, 900); c.fillStyle = "#fecaca"; c.textAlign = "center"; c.fillText(`${a.name.split(" ")[0].toUpperCase()} VOTED ${b.name.split(" ")[0].toUpperCase()}`, W / 2, 1380 + i * 46); c.restore(); c.textAlign = "left"; });
          subtitle(c, s.text ?? "", lf - (s.sayFrom ?? 0), 0, s.sayFrames ?? s.frames, 1560, "#fecaca");
        } else if (s.kind === "meme") {   // a meme beat (MEME_STYLE.md)
          const a = sp ? AV(sp, !!sp.traitor) : undefined;
          if (s.meme === "punch" || s.meme === "say") punchBeat(c, W, H, f, lf, a, (s.mood ?? "shock") as Mood, s.prop, s.cap, r);
          else if (s.meme === "crickets") { c.fillStyle = "#0f172a"; c.fillRect(0, 0, W, H); if (a) sticker(c, a, W / 2, 900, 1.2, "neutral", "sweat", lf, r); c.font = '160px "Noto Color Emoji"'; c.textAlign = "center"; c.fillText("🦗", 200 + Math.sin(lf / 3) * 10, 1300); c.textAlign = "left"; if (s.cap) { memeText(c, s.cap[0] ?? "", 330); memeText(c, s.cap[1] ?? "", 1470, 90); } }
          else if (s.meme === "elevate") { burst(c, W, H, f * 2, "#fde047", "#ca8a04"); const z = 1 + 0.1 * (lf / s.frames); c.save(); c.translate(W / 2, 1000); c.scale(z, z); c.translate(-W / 2, -1000); if (a) sticker(c, a, W / 2, 1000 - 40 * easeOut(clamp(lf / 20)), 1.6, "smirk", "sunglasses", lf, r); c.restore(); if (s.cap) { memeText(c, s.cap[0] ?? "", 330); memeText(c, s.cap[1] ?? "", 1470, 96); } }
          else if (s.meme === "split") {
            c.fillStyle = "#111827"; c.fillRect(0, 0, W, H);
            (s.quotes ?? []).slice(0, 2).forEach((q, i) => { const pq = P(q.who); const y = 260 + i * 640; const k = seg(lf, i * 8, i * 8 + 8); if (k <= 0) return;
              c.save(); c.globalAlpha = clamp(k * 2); c.fillStyle = i ? "#7f1d1d" : "#1e3a8a"; rr(c, 50, y, W - 100, 580, 24); c.fill();
              c.font = MEME_FONT(56); c.fillStyle = "#fde047"; c.fillText((q.label ?? (i ? "NOW" : "THEN")).toUpperCase(), 90, y + 80);
              if (pq) drawAvatar(c, AV(pq, !!pq.traitor), 220, y + 300, 0.55, i ? "smirk" : "talk", r);
              c.font = SANS(44, 800); c.fillStyle = "#fff"; wrap(c, `"${q.text}"`, 560).slice(0, 6).forEach((l, j) => c.fillText(l, 420, y + 170 + j * 56)); c.restore(); });
            if (s.cap) memeText(c, s.cap.join(" "), 1640, 80, 980, "#fde047");
          } else if (s.meme === "sides") {   // who suspects whom, with faces (render review: show the people behind the numbers)
            c.fillStyle = "#0f172a"; c.fillRect(0, 0, W, H);
            if (s.cap) memeText(c, s.cap[0] ?? "", 300, 84, 980, "#fde047");
            (s.sides ?? []).forEach((g, i) => { const y = 440 + i * 400; const k = seg(lf, 6 + i * 14, 18 + i * 14); if (k <= 0) return;
              c.save(); c.globalAlpha = clamp(k * 2); c.fillStyle = "rgba(30,41,59,0.95)"; rr(c, 50, y, W - 100, 360, 24); c.fill(); c.strokeStyle = g.col ?? "#facc15"; c.lineWidth = 6; rr(c, 50, y, W - 100, 360, 24); c.stroke();
              let lf2 = 60; c.font = MEME_FONT(lf2); while (c.measureText(g.label.toUpperCase()).width > 900 && lf2 > 30) { lf2 -= 2; c.font = MEME_FONT(lf2); }
              c.fillStyle = g.col ?? "#facc15"; c.fillText(g.label.toUpperCase(), 90, y + 80);
              const many = g.who.length > 4, sp2 = many ? 118 : 220, zz = many ? 0.27 : 0.42;
              g.who.forEach((id, j) => { const q = P(id); if (!q) return; const x = (many ? 115 : 160) + j * sp2; drawAvatar(c, AV(q, false), x, y + 190, zz, "neutral", r); });
              c.restore(); });
            if (s.cap && s.cap[1]) memeText(c, s.cap[1], 1330, 70, 980);
          } else if (s.meme === "score") {
            burst(c, W, H, f, "#1e3a8a", "#172554");
            const tl2 = (s.cap ?? []); memeText(c, tl2[0] ?? "", 520, 120); memeText(c, tl2[1] ?? "", 1200, 90, 980, "#fde047");
          }
        } else if (s.kind === "rules") {
          sets.board(c, W, H, f);
          tag(c, "THE RULES", W / 2, 380, "#1c1917", GOLD, 40);
          const long = (s.n ?? 0) === 1;
          const rows: [string, string, string][] = s.rows ?? [
            ...(long ? [["3 + 9", "3 secret Traitors. 9 Faithfuls.", "#fca5a5"] as [string, string, string]] : [["AI", "Every player is a free AI model. Black cap = Traitor.", "#93c5fd"] as [string, string, string]]),
            ["NIGHT", "The Traitors murder one Faithful.", "#fca5a5"],
            ["DAY", "Everyone votes one player out.", GOLD],
            ...(long ? [["WIN", "Faithfuls win if every Traitor is banished.", "#86efac"] as [string, string, string]] : []),
          ];
          rows.forEach(([h, t, col], q) => {
            const k = seg(lf, 6 + q * 14, 16 + q * 14); if (k <= 0) return; const y = 500 + q * 190;
            c.save(); c.globalAlpha = clamp(k * 2); c.fillStyle = "rgba(30,21,48,0.95)"; rr(c, 60, y, W - 120, 160, 18); c.fill();
            c.fillStyle = col; rr(c, 60, y, 14, 160, 6); c.fill();
            c.font = SANS(54, 900); c.fillStyle = col; c.fillText(h, 100, y + 98);
            c.font = SANS(40, 800); c.fillStyle = "#fff"; const ls = wrap(c, t, 640); ls.forEach((l, i) => c.fillText(l, 330, y + (ls.length > 1 ? 66 : 94) + i * 50));
            c.restore();
          });
          subtitle(c, s.text ?? "", lf - (s.sayFrom ?? 0), 0, s.sayFrames ?? s.frames, 1500, "#fde68a");
        } else if (s.kind === "count") {
          const night = s.title === "THE TRAITORS' VOTE"; (night ? sets.tower : sets.board)(c, W, H, f);
          tag(c, s.title ?? "THE COUNT", W / 2, 380, night ? "#450a0a" : "#1c1917", night ? "#fecaca" : GOLD, 40);
          const ids = s.present ?? [], tally = s.tally ?? {}, top = Math.max(1, ...ids.map((id) => tally[id] ?? 0));
          const many = ids.length > 5, step = many ? 118 : 170, bh = step - 18, z = many ? 0.27 : 0.36;
          ids.slice(0, 8).forEach((id, q) => {
            const p = P(id); if (!p) return; const k = seg(lf, 4 + q * (many ? 5 : 10), 18 + q * (many ? 5 : 10)); const y = (many ? 520 : 640) + q * step, n = tally[id] ?? 0;
            const lead = n === top;
            c.fillStyle = "rgba(10,8,16,0.85)"; rr(c, 60, y, W - 120, bh, 16); c.fill();
            if (mark && p.traitor) { c.strokeStyle = RED; c.lineWidth = 5; rr(c, 60, y, W - 120, bh, 16); c.stroke(); cloakIcon(c, W - 100, y + 30, 0.55); }
            drawAvatar(c, AV(p), 140, y + bh * 0.42, z, lead ? "shock" : "neutral");
            c.font = SANS(fit(c, p.name.split(" ")[0], 220, many ? 36 : 44, 900), 900); c.fillStyle = "#fff"; c.fillText(p.name.split(" ")[0], 220, y + bh * 0.46);
            c.fillStyle = lead ? RED : "#64748b"; rr(c, 220, y + bh * 0.6, Math.max(8, 560 * (n / top) * easeOut(k)), many ? 26 : 34, 8); c.fill();
            c.font = SANS(many ? 72 : 96, 900); c.fillStyle = lead ? "#fca5a5" : "#e5e7eb"; c.textAlign = "right"; c.fillText(String(Math.round(n * Math.min(1, k * 1.5))), W - 130, y + bh * 0.74); c.textAlign = "left";
          });
          editorsNote(c, s.note, lf);
          subtitle(c, s.text ?? "", lf - (s.sayFrom ?? 0), 0, s.sayFrames ?? s.frames, 1560, "#fde68a");
        } else if (s.kind === "intro" && sp) {
          [sets.lounge, sets.kitchen, sets.garden, sets.diary][((s.n ?? 1) - 1) % 4](c, W, H, f);
          drawAvatar(c, AV(sp), W / 2, 620 + Math.sin(f / 10) * 4, 1.5, speaking ? talkMood(f) : "smile", r);
          c.fillStyle = "rgba(10,8,16,0.9)"; rr(c, 60, 1050, W - 120, 300, 22); c.fill(); c.fillStyle = sp.avatar.signature; c.fillRect(60, 1050, W - 120, 10);
          c.textAlign = "left"; c.font = SANS(fit(c, sp.name, 600, 58, 900), 900); c.fillStyle = "#fff"; c.fillText(sp.name, 100, 1125);
          c.font = SANS(32, 700); c.fillStyle = "#e9d5ff"; c.fillText(`${sp.age} · ${sp.gender} · ${sp.archetype}`, 100, 1172);
          c.font = SANS(fit(c, `AI: ${sp.model} (${sp.maker})`, 880, 42, 900), 900); c.fillStyle = GOLD; c.fillText(`AI: ${sp.model} (${sp.maker})`, 100, 1222);
          c.font = SANS(22, 800); c.fillStyle = "#94a3b8"; c.fillText("PERSONALITY WE GAVE THE AI (0-10):", 100, 1254);
          Object.entries(sp.traits).forEach(([t, v], q) => { const x = 100 + (q % 4) * 230, y = 1292 + Math.floor(q / 4) * 42; c.font = SANS(28, 800); c.fillStyle = "#e2e8f0"; c.fillText(`${t} ${v}`, x, y); c.fillStyle = sp.avatar.signature; c.fillRect(x, y + 8, v * 18, 7); });
          if (s.n) tag(c, `${s.n} OF ${s.of}`, W - 160, 380, "#1f2937", "#fde68a", 30);
          if (speaking) subtitle(c, s.text ?? "", lf - (s.sayFrom ?? 0), 0, s.sayFrames ?? s.frames, 1470);
        } else if ((s.kind === "room" || s.kind === "rt" || s.kind === "tower") && s.present) {
          const setName = s.kind === "rt" ? "round_table" : s.kind === "tower" ? "tower" : s.room ?? "lounge";
          (sets[setName] ?? sets.lounge)(c, W, H, f);
          const ids = s.present, many = ids.length > 5;
          const sc = many ? 0.62 : ids.length > 3 ? 0.8 : 1.0;
          const pos = many ? [...row(Math.ceil(ids.length / 2), 700, sc), ...row(Math.floor(ids.length / 2), 1000, sc)] : row(ids.length, 900, sc);
          if (s.who && ids.includes(s.who)) {   // a soft spotlight behind whoever is speaking
            const [sx, sy] = pos[ids.indexOf(s.who)];
            c.save(); const g = c.createRadialGradient(sx, sy - 40, 20, sx, sy - 40, 260 * sc); g.addColorStop(0, "rgba(254,243,199,0.55)"); g.addColorStop(1, "rgba(254,243,199,0)"); c.fillStyle = g; c.fillRect(sx - 300, sy - 340, 600, 600); c.restore();
          }
          ids.forEach((id, i) => {
            const p = P(id); if (!p) return;
            const me = id === s.who; const [x, y] = pos[i];
            const z = me ? sc * 1.18 : sc;
            c.save(); if (!me) c.globalAlpha = 0.72;
            drawAvatar(c, AV(p), x, y - (me ? 30 + Math.sin(f / 6) * 4 : 0), z, me && speaking ? talkMood(f) : "neutral", r);
            c.restore();
          });
          if (s.kind === "tower") tag(c, `THE TOWER · NIGHT ${s.n ?? ""} · TRAITORS ONLY`, W / 2, 380, "#450a0a", "#fecaca", 30);
          else if (s.kind === "rt") tag(c, `THE ROUND TABLE · DAY ${s.n ?? ""}`, W / 2, 380, "#1c1917", GOLD, 32);
          else tag(c, `${(s.room ?? "").toUpperCase()} · DAY ${s.n ?? ""}`, W / 2, 380, "rgba(0,0,0,0.65)", "#fff", 30);
          if (s.kind === "rt" && s.tag) tag(c, s.tag, W / 2, 470, s.tag === "DEFENDS" ? "#1d4ed8" : "#c2410c", "#fff", 40);
          if (s.kind === "rt" && s.accuse && P(s.accuse)) { const q = P(s.accuse)!; const k = seg(lf, 10, 20); if (k > 0) { c.save(); c.globalAlpha = clamp(k * 2); tag(c, `ACCUSES 👉 ${q.name.split(" ")[0].toUpperCase()}`, W / 2, 470, "#b91c1c", "#fff", 44); c.restore(); } }
          if (sp) nameCard(c, sp, 60, 1180, 720, k0, mark);
          editorsNote(c, s.note, lf);
          if (speaking) subtitle(c, s.text ?? "", lf - (s.sayFrom ?? 0), 0, s.sayFrames ?? s.frames);
        } else if (s.kind === "whisper" && sp) {
          sets.lounge(c, W, H, f); c.fillStyle = "rgba(0,0,0,0.55)"; c.fillRect(0, 0, W, H);
          const to = P(s.to);
          drawAvatar(c, AV(sp), 380, 860, 1.05, speaking ? talkMood(f) : "neutral", r);
          if (to) drawAvatar(c, AV(to), 760, 900, 0.95, "neutral", r);
          tag(c, `WHISPER · ${sp.name.split(" ")[0]} → ${to ? to.name.split(" ")[0] : ""}`, W / 2, 380, "#111827", "#c4b5fd", 32);
          nameCard(c, sp, 60, 1180, 720, k0, mark);
          editorsNote(c, s.note, lf);
          if (speaking) subtitle(c, s.text ?? "", lf - (s.sayFrom ?? 0), 0, s.sayFrames ?? s.frames, 1400, "#e9d5ff");
        } else if (s.kind === "diary" && sp) {
          sets.diary(c, W, H, f);
          drawAvatar(c, AV(sp), W / 2, 760, 1.35, speaking ? talkMood(f) : "neutral", r);
          tag(c, "DIARY ROOM", W / 2, 380, "#7f1d1d", "#fff", 34);
          nameCard(c, sp, 60, 1180, 720, k0, mark);
          editorsNote(c, s.note, lf);
          if (speaking) subtitle(c, s.text ?? "", lf - (s.sayFrom ?? 0), 0, s.sayFrames ?? s.frames);
        } else if (s.kind === "host") {
          const st = s.room ?? "board"; (sets[st] ?? sets.board)(c, W, H, f);
          const v = P(s.who);
          if (!v && s.present && s.present.length) {   // e.g. the players tied in the vote
            const pos = row(s.present.length, 820, 0.9);
            s.present.forEach((id, i) => { const p = P(id); if (p) { drawAvatar(c, AV(p), pos[i][0], pos[i][1], 0.9, "shock", r); nameCard(c, p, pos[i][0] - 160, 1080, 320, k0, mark, false); } });
          }
          if (v) {
            drawAvatar(c, AV(v), W / 2, 780, 1.3, s.role === "murder" ? "sad" : "neutral", r);
            if (s.role === "murder") { c.save(); c.globalAlpha = 0.85 * seg(lf, 6, 16); c.strokeStyle = RED; c.lineWidth = 26; c.beginPath(); c.moveTo(W / 2 - 220, 560); c.lineTo(W / 2 + 220, 1000); c.moveTo(W / 2 + 220, 560); c.lineTo(W / 2 - 220, 1000); c.stroke(); c.restore(); }
            nameCard(c, v, 60, 1180, 720, k0, mark);
          }
          c.fillStyle = "rgba(0,0,0,0.78)"; rr(c, 60, 300, W - 120, 150, 18); c.fill();
          c.textAlign = "center"; c.font = SANS(fit(c, s.title ?? "", W - 180, 60, 900), 900); c.fillStyle = s.role === "murder" ? "#fca5a5" : GOLD; c.fillText(s.title ?? "", W / 2, 398); c.textAlign = "left";
          subtitle(c, s.text ?? "", lf - (s.sayFrom ?? 0), 0, s.sayFrames ?? s.frames, 1400, "#fde68a");
        } else if (s.kind === "vote" && sp) {
          sets.board(c, W, H, f);
          tag(c, `THE VOTE · DAY ${s.n ?? ""}`, W / 2, 360, "#1c1917", GOLD, 34);
          const tally = s.tally ?? {}; const ids = s.present ?? [];
          ids.forEach((id, i) => {   // the board: every living player with their running count
            const p = P(id); if (!p) return; const col = i % 3, rowi = Math.floor(i / 3);
            const x = 70 + col * 320, y = 440 + rowi * 150;
            c.fillStyle = id === s.vote ? "#7f1d1d" : "#1e1530"; rr(c, x, y, 300, 130, 14); c.fill();
            if (mark && p.traitor) { c.strokeStyle = RED; c.lineWidth = 4; rr(c, x, y, 300, 130, 14); c.stroke(); cloakIcon(c, x + 272, y + 28, 0.5); }
            drawAvatar(c, AV(p), x + 60, y + 52, 0.3, "neutral");
            c.font = SANS(fit(c, p.name.split(" ")[0], 150, 30, 900), 900); c.fillStyle = "#fff"; c.fillText(p.name.split(" ")[0], x + 120, y + 56);
            const n = tally[id] ?? 0; for (let q = 0; q < n; q++) { c.fillStyle = GOLD; c.beginPath(); c.arc(x + 132 + q * 26, y + 96, 10, 0, 7); c.fill(); }
          });
          const tv = P(s.vote); const yb = 1180;
          c.fillStyle = "rgba(10,8,16,0.92)"; rr(c, 40, yb - 20, W - 80, 170, 18); c.fill();
          drawAvatar(c, AV(sp), 130, yb + 60, 0.42, speaking ? talkMood(f) : "neutral");
          c.font = SANS(40, 900); c.fillStyle = "#fff"; c.fillText(sp.name.split(" ")[0], 230, yb + 40);
          c.font = SANS(34, 800); c.fillStyle = "#cbd5e1"; c.fillText("votes for", 230, yb + 90);
          if (tv) { c.font = SANS(fit(c, tv.name, 460, 52, 900), 900); c.fillStyle = "#fca5a5"; c.fillText(tv.name, 420, yb + 90); }
          editorsNote(c, s.note, lf, 990);
          subtitle(c, s.reason ? `"${s.reason}"` : "", lf, 0, s.frames, 1440, "#e5e7eb");
        } else if (s.kind === "banish" && sp) {
          sets.round_table(c, W, H, f);
          drawAvatar(c, AV(sp), W / 2, 760, 1.35, speaking ? talkMood(f) : "sad", r);
          tag(c, "BANISHED", W / 2, 380, "#7f1d1d", "#fff", 38);
          nameCard(c, sp, 60, 1180, 720, k0, mark);
          if (speaking) subtitle(c, s.text ?? "", lf - (s.sayFrom ?? 0), 0, s.sayFrames ?? s.frames);
        } else if (s.kind === "reveal" && sp) {
          sets.round_table(c, W, H, f); c.fillStyle = "rgba(0,0,0,0.6)"; c.fillRect(0, 0, W, H);
          drawAvatar(c, AV(sp), W / 2, 700, 1.2, s.role === "traitor" ? "smirk" : "sad", r);
          const k = seg(lf, 20, 34), z = 1.6 - 0.6 * easeOut(k);
          if (k > 0) { c.save(); c.translate(W / 2, 1110); c.scale(z, z); c.globalAlpha = clamp(k * 3); c.fillStyle = s.role === "traitor" ? RED : "#0f766e"; rr(c, -360, -90, 720, 160, 22); c.fill();
            c.textAlign = "center"; c.font = SANS(96, 900); c.fillStyle = "#fff"; c.fillText(s.role === "traitor" ? "TRAITOR" : "FAITHFUL", 0, 30); c.restore(); c.textAlign = "left"; }
          c.textAlign = "center"; c.font = SANS(44, 800); c.fillStyle = "#e5e7eb"; c.fillText(`${sp.name} was...`, W / 2, 380); c.textAlign = "left";
        } else if (s.kind === "draw") {
          sets.tower(c, W, H, f);
          const ids = tl.cast.map((p) => p.id); const k = seg(lf, 30, 50);
          ids.forEach((id, i) => {
            const p = P(id)!; const x = 150 + (i % 4) * 260, y = 560 + Math.floor(i / 4) * 300;
            const isT = (s.traitors ?? []).includes(id);
            c.save(); if (k > 0 && !isT) c.globalAlpha = 1 - 0.65 * k;
            drawAvatar(c, AV(p, isT && k > 0), x, y, 0.62, "neutral", r);
            if (isT && k > 0) { c.globalAlpha = clamp(k * 2); c.strokeStyle = RED; c.lineWidth = 6; c.beginPath(); c.arc(x, y + 40, 150, 0, 7); c.stroke(); }
            c.restore();
            c.font = SANS(isT && k > 0 ? 44 : 32, 900); c.fillStyle = isT && k > 0 ? "#fca5a5" : "#e5e7eb"; c.textAlign = "center"; c.fillText(p.name.split(" ")[0], x, y + 236); c.textAlign = "left";
          });
          tag(c, k > 0.5 ? "THE TRAITORS (only you know)" : "THE DRAW", W / 2, 380, "#450a0a", "#fecaca", 36);
          subtitle(c, s.text ?? "", lf - (s.sayFrom ?? 0), 0, s.sayFrames ?? s.frames, 1440, "#fde68a");
        } else if (s.kind === "end") {
          sets.title(c, W, H, f);
          c.textAlign = "center"; c.font = SANS(64, 900); c.fillStyle = GOLD; const tl3 = wrap(c, s.title ?? "", 940); tl3.forEach((t, q) => c.fillText(t, W / 2, 700 + q * 80));
          c.font = SANS(34, 700); c.fillStyle = "#cbd5e1"; wrap(c, s.sub ?? "", 940).forEach((t, q) => c.fillText(t, W / 2, 700 + tl3.length * 80 + 90 + q * 46)); c.textAlign = "left";
        }
        const oy = s.kind === "rt" && (s.accuse || s.tag) ? 570 : (s.kind === "plan" || s.kind === "think" || s.kind === "vote") ? 1060 : 480;   // overlays keep clear of chips, cards and the vote grid
        let lane = 0;   // badges stack downwards; the ghost has its own place
        (s.over ?? []).forEach((o) => { const y = o.type === "ghost" ? oy : oy + 100 * lane; if (o.type !== "ghost") lane++; overlay(c, o, lf, (id?: string) => { const q = P(id); return q ? AV(q, false) : undefined; }, r, y); });
        // the series bug
        if (s.kind !== "meme") c.font = SANS(28, 900), c.fillStyle = "rgba(255,255,255,0.85)", c.fillText(`AI TRAITORS · EP ${tl.episode}${tl.id.startsWith("r2") ? "  ·  BLACK CAP = TRAITOR" : ""}`, 40, 250);
      }} />
    </AbsoluteFill>
  );
};
