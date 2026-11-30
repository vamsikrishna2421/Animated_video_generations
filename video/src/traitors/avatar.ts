// AI Traitors: the 12 locked contestant avatars (traitors/cast.json "avatar"), one drawing used everywhere (cast sheet,
// name cards, rooms, round table, vote board, diary room). Bust portrait: head centre at (0, 0), head about 200 px wide at
// scale 1, shoulders to y = 300. Distinct per contestant: skin, hair style + hair colour, signature colour (the top),
// one signature accessory.
import { Ctx, stroke, circlePts } from "../reel/loop/crayon";

export type AvatarSpec = { skin: string; hair: string; hair_color: string; signature: string; accessory: string; label?: string; cap?: boolean };
export type Mood = "neutral" | "smile" | "talk" | "shock" | "smirk" | "sad" | "angry";
const INK = "#1f1a17";

const shade = (hex: string, k: number) => {   // k < 1 darker, > 1 lighter
  const n = parseInt(hex.slice(1), 16);
  const ch = (s: number) => Math.max(0, Math.min(255, Math.round(((n >> s) & 255) * k)));
  return `rgb(${ch(16)},${ch(8)},${ch(0)})`;
};

const hairBack = (c: Ctx, h: string, col: string) => {
  c.fillStyle = col;
  if (h === "braid") { c.beginPath(); c.ellipse(0, -10, 112, 120, 0, Math.PI, 0); c.fill(); c.fillRect(-112, -10, 224, 40); for (let q = 0; q < 5; q++) { c.beginPath(); c.ellipse(92, 50 + q * 44, 22, 26, 0.2, 0, 7); c.fill(); } }
  if (h === "grey_bun") { c.beginPath(); c.arc(0, -118, 50, 0, 7); c.fill(); }
  if (h === "bob") { c.beginPath(); c.ellipse(0, 0, 122, 126, 0, Math.PI, 0); c.fill(); c.fillRect(-122, -4, 244, 74); }
  if (h === "wavy_grey_streak") { c.beginPath(); c.ellipse(0, 6, 128, 132, 0, Math.PI, 0); c.fill(); for (let q = -1; q <= 1; q += 2) { c.beginPath(); c.moveTo(q * 128, 0); c.quadraticCurveTo(q * 150, 90, q * 116, 150); c.lineTo(q * 80, 150); c.lineTo(q * 92, 0); c.fill(); } }
  if (h === "high_ponytail") { c.beginPath(); c.moveTo(20, -120); c.quadraticCurveTo(150, -170, 140, -30); c.quadraticCurveTo(120, 40, 150, 90); c.quadraticCurveTo(90, 40, 60, -90); c.fill(); }
  if (h === "long_wavy_tips") {
    c.beginPath(); c.ellipse(0, 6, 126, 130, 0, Math.PI, 0); c.fill();
    for (let q = -1; q <= 1; q += 2) { c.beginPath(); c.moveTo(q * 126, 0); c.quadraticCurveTo(q * 156, 120, q * 120, 230); c.lineTo(q * 78, 220); c.lineTo(q * 90, 0); c.fill();
      c.fillStyle = "#9f1239"; c.beginPath(); c.moveTo(q * 140, 170); c.quadraticCurveTo(q * 140, 210, q * 120, 230); c.lineTo(q * 80, 220); c.lineTo(q * 84, 170); c.fill(); c.fillStyle = col; }
  }
};
const hairFront = (c: Ctx, h: string, col: string) => {
  c.fillStyle = col;
  const cap = (top: number, depth: number) => { c.beginPath(); c.moveTo(-102, -34); c.quadraticCurveTo(-108, top, 0, top - 8); c.quadraticCurveTo(108, top, 102, -34); c.quadraticCurveTo(80, -52 - depth, 40, -64 - depth * 0.5); c.quadraticCurveTo(0, -56 - depth * 0.4, -40, -66 - depth * 0.5); c.quadraticCurveTo(-80, -54 - depth, -102, -34); c.fill(); };
  if (h === "braid" || h === "bob" || h === "long_wavy_tips" || h === "wavy_grey_streak" || h === "high_ponytail") {
    c.beginPath(); c.moveTo(-108, 10); c.quadraticCurveTo(-112, -122, 0, -126); c.quadraticCurveTo(112, -122, 108, 10); c.quadraticCurveTo(70, -70, 10, -60); c.quadraticCurveTo(-60, -80, -108, 10); c.fill();
    if (h === "wavy_grey_streak") { c.strokeStyle = "#e5e7eb"; c.lineWidth = 16; c.beginPath(); c.moveTo(-30, -122); c.quadraticCurveTo(-90, -80, -112, 20); c.stroke(); }
    if (h === "bob") { c.beginPath(); c.moveTo(-108, -60); c.lineTo(108, -60); c.lineTo(100, -30); c.quadraticCurveTo(0, -10, -100, -30); c.fill(); }
  }
  if (h === "grey_bun") { c.beginPath(); c.moveTo(-106, 0); c.quadraticCurveTo(-110, -118, 0, -120); c.quadraticCurveTo(110, -118, 106, 0); c.quadraticCurveTo(60, -80, 0, -84); c.quadraticCurveTo(-60, -80, -106, 0); c.fill(); }
  if (h === "side_part") { cap(-128, 30); c.beginPath(); c.moveTo(-20, -126); c.quadraticCurveTo(80, -150, 110, -60); c.quadraticCurveTo(70, -100, -20, -100); c.fill(); }
  if (h === "buzz_moustache") { c.save(); c.globalAlpha = 0.85; cap(-112, 4); c.restore(); }
  if (h === "curly") { for (let q = 0; q < 13; q++) { const a = Math.PI + (q / 12) * Math.PI; c.beginPath(); c.arc(Math.cos(a) * 104, Math.sin(a) * 104 - 6, 34, 0, 7); c.fill(); } c.beginPath(); c.arc(0, -96, 50, 0, 7); c.fill(); }
  if (h === "bald_white_beard") { [-1, 1].forEach((q) => { c.beginPath(); c.ellipse(q * 100, -20, 18, 44, q * 0.2, 0, 7); c.fill(); }); }
  if (h === "short_stubble" || h === "short_moustache") cap(-118, 16);
};
const faceHair = (c: Ctx, h: string, col: string) => {
  if (h === "buzz_moustache" || h === "short_moustache") { c.fillStyle = col; c.beginPath(); c.moveTo(-44, 46); c.quadraticCurveTo(0, 26, 44, 46); c.quadraticCurveTo(30, 58, 0, 48); c.quadraticCurveTo(-30, 58, -44, 46); c.fill(); }
  if (h === "bald_white_beard") { c.fillStyle = col; c.beginPath(); c.moveTo(-86, 10); c.quadraticCurveTo(-80, 120, 0, 132); c.quadraticCurveTo(80, 120, 86, 10); c.quadraticCurveTo(60, 70, 30, 66); c.quadraticCurveTo(0, 50, -30, 66); c.quadraticCurveTo(-60, 70, -86, 10); c.fill(); }
  if (h === "short_stubble") { c.save(); c.globalAlpha = 0.28; c.fillStyle = col; c.beginPath(); c.moveTo(-84, 20); c.quadraticCurveTo(-70, 110, 0, 116); c.quadraticCurveTo(70, 110, 84, 20); c.lineTo(60, 60); c.lineTo(-60, 60); c.fill(); c.restore(); }
};

export const drawAvatar = (c: Ctx, a: AvatarSpec, x: number, y: number, s: number, mood: Mood = "neutral", r?: () => number, blink = false) => {
  c.save(); c.translate(x, y); c.scale(s, s);
  // shoulders in the signature colour
  c.fillStyle = a.signature; c.beginPath(); c.moveTo(-60, 110); c.quadraticCurveTo(-190, 130, -200, 300); c.lineTo(200, 300); c.quadraticCurveTo(190, 130, 60, 110); c.closePath(); c.fill();
  c.fillStyle = shade(a.signature, 0.8); c.fillRect(-200, 280, 400, 20);
  // neck
  c.fillStyle = shade(a.skin, 0.88); c.fillRect(-34, 70, 68, 60);
  hairBack(c, a.hair, a.hair_color);
  // head
  c.fillStyle = a.skin; c.beginPath(); c.ellipse(0, 0, 100, 116, 0, 0, 7); c.fill();
  [-1, 1].forEach((q) => { c.beginPath(); c.ellipse(q * 100, 6, 16, 24, 0, 0, 7); c.fill(); });   // ears
  hairFront(c, a.hair, a.hair_color);
  faceHair(c, a.hair, a.hair_color);
  // eyes and brows
  const eyeY = -6, eo = mood === "shock" ? 15 : 11;
  [-38, 38].forEach((ex) => {
    if (blink) { c.strokeStyle = INK; c.lineWidth = 5; c.beginPath(); c.moveTo(ex - 13, eyeY); c.lineTo(ex + 13, eyeY); c.stroke(); }
    else { c.fillStyle = "#fff"; c.beginPath(); c.ellipse(ex, eyeY, 16, eo + 3, 0, 0, 7); c.fill(); c.fillStyle = INK; c.beginPath(); c.arc(ex + (mood === "smirk" ? 4 : 0), eyeY + 1, 8, 0, 7); c.fill(); }
    c.strokeStyle = a.hair === "bald_white_beard" ? "#d4d4d8" : shade(a.hair_color, 1.0); c.lineWidth = 8; c.lineCap = "round"; c.beginPath();
    const tilt = mood === "angry" ? (ex < 0 ? 10 : -10) : mood === "sad" ? (ex < 0 ? -8 : 8) : mood === "shock" ? 0 : 0;
    const lift = mood === "shock" ? -10 : 0;
    c.moveTo(ex - 20, eyeY - 28 + lift - tilt); c.lineTo(ex + 20, eyeY - 28 + lift + tilt); c.stroke();
  });
  // nose
  c.strokeStyle = shade(a.skin, 0.7); c.lineWidth = 5; c.beginPath(); c.moveTo(0, 8); c.quadraticCurveTo(-10, 30, 4, 34); c.stroke();
  // mouth
  c.strokeStyle = INK; c.lineWidth = 6; c.fillStyle = "#7f1d1d";
  const my = 64;
  if (mood === "smile") { c.beginPath(); c.arc(0, my - 18, 30, 0.2 * Math.PI, 0.8 * Math.PI); c.stroke(); }
  else if (mood === "talk") { c.beginPath(); c.ellipse(0, my, 20, 12, 0, 0, 7); c.fill(); }
  else if (mood === "shock") { c.beginPath(); c.ellipse(0, my + 2, 14, 18, 0, 0, 7); c.fill(); }
  else if (mood === "smirk") { c.beginPath(); c.moveTo(-22, my + 2); c.quadraticCurveTo(10, my + 10, 28, my - 8); c.stroke(); }
  else if (mood === "sad") { c.beginPath(); c.arc(0, my + 22, 24, 1.2 * Math.PI, 1.8 * Math.PI); c.stroke(); }
  else if (mood === "angry") { c.beginPath(); c.moveTo(-26, my + 4); c.lineTo(26, my + 4); c.stroke(); }
  else { c.beginPath(); c.moveTo(-20, my); c.quadraticCurveTo(0, my + 6, 20, my); c.stroke(); }
  accessory(c, a);
  if (a.cap) traitorCap(c);
  if (a.label) {   // the character's name printed on the shirt
    const t = a.label.toUpperCase(); let fs = 54; c.font = `900 ${fs}px Arial, sans-serif`;
    while (c.measureText(t).width > 250 && fs > 24) { fs -= 2; c.font = `900 ${fs}px Arial, sans-serif`; }
    c.textAlign = "center"; c.lineJoin = "round"; c.lineWidth = 9; c.strokeStyle = shade(a.signature, 0.45); c.strokeText(t, 0, 250);
    c.fillStyle = "#ffffff"; c.fillText(t, 0, 250); c.textAlign = "left";
  }
  if (r) stroke(c, circlePts(0, 0, 100, 116), INK, 3, r, { passes: 1, alpha: 0.45 });
  c.restore();
};

// The Traitor cap (Vamsi, Nov 30): an audience-only mark like the old hood. A black cap, a red brim and band, and a red
// villain's mask on the front; it replaces any head accessory (Raghav's flat cap, Zoya's sunglasses on her head).
const HEADWEAR = ["beanie", "flat_cap", "sunglasses_on_head"];
const traitorCap = (c: Ctx) => {
  c.save();
  c.fillStyle = "#0b0b0f"; c.beginPath(); c.moveTo(-112, -52); c.quadraticCurveTo(-112, -178, 0, -182); c.quadraticCurveTo(112, -178, 112, -52); c.closePath(); c.fill();
  c.fillStyle = "#dc2626"; c.fillRect(-112, -70, 224, 18);   // band
  c.beginPath(); c.ellipse(0, -50, 138, 26, 0, 0, Math.PI); c.fill();   // brim
  c.fillStyle = "#991b1b"; c.beginPath(); c.ellipse(0, -50, 138, 10, 0, 0, Math.PI); c.fill();
  c.fillStyle = "#dc2626"; c.beginPath();   // the mask emblem
  c.moveTo(-46, -122); c.quadraticCurveTo(0, -140, 46, -122); c.quadraticCurveTo(50, -98, 22, -96); c.quadraticCurveTo(0, -112, -22, -96); c.quadraticCurveTo(-50, -98, -46, -122); c.fill();
  c.fillStyle = "#0b0b0f"; [-22, 22].forEach((ex) => { c.beginPath(); c.ellipse(ex, -114, 9, 6, 0, 0, 7); c.fill(); });
  c.restore();
};

const accessory = (c: Ctx, a: AvatarSpec) => {
  const k = a.accessory;
  if (a.cap && HEADWEAR.includes(k)) return;
  c.lineCap = "round";
  if (k === "round_glasses") { c.strokeStyle = "#cbd5e1"; c.lineWidth = 6; [-38, 38].forEach((ex) => { c.beginPath(); c.arc(ex, -6, 26, 0, 7); c.stroke(); }); c.beginPath(); c.moveTo(-12, -8); c.lineTo(12, -8); c.stroke(); }
  if (k === "wristwatch") { c.fillStyle = "#f8fafc"; c.beginPath(); c.moveTo(-34, 112); c.lineTo(0, 170); c.lineTo(34, 112); c.closePath(); c.fill();   // a white shirt collar under the blazer
    c.fillStyle = "#d4a017"; c.beginPath(); c.arc(150, 250, 24, 0, 7); c.fill(); c.fillStyle = "#fffbeb"; c.beginPath(); c.arc(150, 250, 15, 0, 7); c.fill(); c.strokeStyle = INK; c.lineWidth = 3; c.beginPath(); c.moveTo(150, 250); c.lineTo(150, 240); c.moveTo(150, 250); c.lineTo(158, 252); c.stroke(); }
  if (k === "jasmine_flowers") { c.fillStyle = "#fefce8"; for (let q = 0; q < 7; q++) { c.beginPath(); c.arc(-60 + q * 20, -150 + Math.abs(q - 3) * 6, 11, 0, 7); c.fill(); } c.fillStyle = "#86efac"; c.fillRect(-64, -140, 128, 5); }
  if (k === "gold_chain") { c.strokeStyle = "#eab308"; c.lineWidth = 7; c.beginPath(); c.moveTo(-40, 118); c.quadraticCurveTo(0, 190, 40, 118); c.stroke(); }
  if (k === "headphones") { c.strokeStyle = "#e5e7eb"; c.lineWidth = 12; c.beginPath(); c.moveTo(-70, 150); c.quadraticCurveTo(0, 200, 70, 150); c.stroke(); c.fillStyle = "#f472b6"; [-1, 1].forEach((q) => { c.beginPath(); c.ellipse(q * 74, 140, 22, 30, q * 0.4, 0, 7); c.fill(); }); }
  if (k === "beanie") { c.fillStyle = "#f97316"; c.beginPath(); c.moveTo(-112, -50); c.quadraticCurveTo(-110, -170, 0, -172); c.quadraticCurveTo(110, -170, 112, -50); c.closePath(); c.fill(); c.fillStyle = "#c2410c"; c.fillRect(-116, -66, 232, 26); c.fillStyle = "#fed7aa"; c.beginPath(); c.arc(0, -178, 18, 0, 7); c.fill(); }
  if (k === "chess_brooch") { c.fillStyle = "#e5e7eb"; c.beginPath(); c.moveTo(110, 170); c.lineTo(132, 170); c.lineTo(128, 200); c.lineTo(114, 200); c.closePath(); c.fill(); c.beginPath(); c.arc(121, 160, 12, 0, 7); c.fill(); c.fillRect(106, 200, 30, 8); }
  if (k === "flat_cap") { c.fillStyle = "#57534e"; c.beginPath(); c.moveTo(-108, -60); c.quadraticCurveTo(-90, -150, 10, -146); c.quadraticCurveTo(110, -140, 116, -66); c.closePath(); c.fill(); c.fillStyle = "#44403c"; c.beginPath(); c.ellipse(40, -62, 96, 18, -0.05, 0, Math.PI); c.fill(); }
  if (k === "hoop_earrings") { c.strokeStyle = "#facc15"; c.lineWidth = 6; [-1, 1].forEach((q) => { c.beginPath(); c.arc(q * 104, 50, 20, 0, 7); c.stroke(); }); }
  if (k === "tie") { c.fillStyle = "#f8fafc"; c.beginPath(); c.moveTo(-50, 110); c.lineTo(0, 190); c.lineTo(50, 110); c.closePath(); c.fill(); c.fillStyle = "#7f1d1d"; c.beginPath(); c.moveTo(-12, 122); c.lineTo(12, 122); c.lineTo(20, 260); c.lineTo(0, 290); c.lineTo(-20, 260); c.closePath(); c.fill(); }
  if (k === "sunglasses_on_head") { c.fillStyle = "#111827"; [-36, 36].forEach((ex) => { c.beginPath(); c.ellipse(ex, -112, 30, 18, 0, 0, 7); c.fill(); }); c.fillRect(-10, -116, 20, 6); }
  if (k === "shoulder_towel") { c.fillStyle = "#f8fafc"; c.beginPath(); c.moveTo(40, 112); c.quadraticCurveTo(140, 110, 180, 160); c.lineTo(160, 300); c.lineTo(110, 300); c.lineTo(120, 170); c.quadraticCurveTo(90, 140, 30, 140); c.closePath(); c.fill(); c.strokeStyle = "#dc2626"; c.lineWidth = 4; c.beginPath(); c.moveTo(112, 280); c.lineTo(160, 280); c.stroke(); }
};

// The audience-only Traitor mark (Bujji's decision, Nov 27): a small dark cloak icon. Drawn next to a name card.
export const cloakIcon = (c: Ctx, x: number, y: number, s: number) => {
  c.save(); c.translate(x, y); c.scale(s, s);
  c.beginPath(); c.moveTo(0, -30); c.quadraticCurveTo(26, -30, 24, 0); c.lineTo(30, 34); c.lineTo(-30, 34); c.lineTo(-24, 0); c.quadraticCurveTo(-26, -30, 0, -30);
  c.fillStyle = "#b91c1c"; c.fill(); c.strokeStyle = "#fecaca"; c.lineWidth = 4; c.stroke();
  c.fillStyle = "#1f0a0a"; c.beginPath(); c.ellipse(0, -6, 12, 14, 0, 0, 7); c.fill();
  c.restore();
};
