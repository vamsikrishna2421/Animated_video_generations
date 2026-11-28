import React from "react";
import { AbsoluteFill } from "remotion";
import { CrayonCanvas } from "../reel/loop/CrayonCanvas";
import { rng } from "../reel/loop/crayon";
import { drawAvatar, AvatarSpec } from "./avatar";
import castData from "../../../traitors/cast.json";

// AI Traitors Season 1: the labelled 12-avatar cast sheet (for Bujji's approval; also the EP1 reference).
type Card = { id: string; name: string; age: number; gender: string; model: string; archetype: string; traits: Record<string, number>; avatar: AvatarSpec };
const D = castData as unknown as { cast: Card[]; models: Record<string, { label: string; maker: string }>; trait_names: string[] };
const SANS = (s: number, w = 800) => `${w} ${s}px Arial, sans-serif`;

export const CastSheet: React.FC = () => (
  <AbsoluteFill style={{ background: "#120b1e" }}>
    <CrayonCanvas grainAmt={0.08} vig={0.25} draw={(c, W, H, f, boil) => {
      const r = rng(77 + boil);
      c.fillStyle = "#120b1e"; c.fillRect(0, 0, W, H);
      c.textAlign = "center"; c.font = SANS(54, 900); c.fillStyle = "#fef3c7"; c.fillText("AI TRAITORS · SEASON 1 · THE CAST", W / 2, 70);
      c.font = SANS(24, 700); c.fillStyle = "#c4b5fd"; c.fillText("12 characters, each played by a free local AI model · roles are drawn in secret after Episode 1", W / 2, 106);
      const cols = 4, tw = W / cols, th = (H - 130) / 3;
      D.cast.forEach((p, i) => {
        const x0 = (i % cols) * tw, y0 = 130 + Math.floor(i / cols) * th;
        c.fillStyle = "#1e1530"; c.beginPath(); c.roundRect(x0 + 10, y0 + 8, tw - 20, th - 16, 18); c.fill();
        c.fillStyle = p.avatar.signature; c.fillRect(x0 + 10, y0 + 8, tw - 20, 10);
        drawAvatar(c, p.avatar, x0 + 120, y0 + 150, 0.55, "neutral", r);
        c.textAlign = "left";
        c.font = SANS(30, 900); c.fillStyle = "#fff"; c.fillText(p.name, x0 + 230, y0 + 64);
        const sub = `${p.age} · ${p.gender} · ${p.archetype}`; let fs = 21; c.font = SANS(fs, 700); while (c.measureText(sub).width > tw - 250 && fs > 14) { fs -= 1; c.font = SANS(fs, 700); }
        c.fillStyle = "#e9d5ff"; c.fillText(sub, x0 + 230, y0 + 96);
        const m = D.models[p.model];
        c.fillStyle = "#0f172a"; c.beginPath(); c.roundRect(x0 + 230, y0 + 110, Math.min(tw - 250, 30 + c.measureText(`${m.label} (${m.maker})`).width), 34, 8); c.fill();
        c.font = SANS(20, 800); c.fillStyle = "#fde68a"; c.fillText(`${m.label} (${m.maker})`, x0 + 244, y0 + 134);
        D.trait_names.forEach((t, q) => {
          const yy = y0 + 176 + q * 26, v = p.traits[t];
          c.font = SANS(18, 700); c.fillStyle = "#cbd5e1"; c.fillText(t, x0 + 230, yy + 6);
          c.fillStyle = "#334155"; c.fillRect(x0 + 340, yy - 8, 100, 14);
          c.fillStyle = p.avatar.signature; c.fillRect(x0 + 340, yy - 8, 10 * v, 14);
          c.fillStyle = "#fff"; c.fillText(String(v), x0 + 448, yy + 6);
        });
        c.font = SANS(17, 700); c.fillStyle = "#94a3b8"; c.fillText(`look: ${p.avatar.hair.replace(/_/g, " ")} · ${p.avatar.accessory.replace(/_/g, " ")}`, x0 + 24, y0 + th - 30);
      });
    }} />
  </AbsoluteFill>
);
