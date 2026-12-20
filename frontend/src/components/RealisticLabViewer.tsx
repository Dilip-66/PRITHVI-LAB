
"use client";

import { useState } from "react";
import dynamic from "next/dynamic";

const PhysicsLab = dynamic(() => import("@/components/PhysicsLab"), {
  ssr: false,
  loading: () => (
    <div
      className="flex flex-col items-center justify-center h-full bg-[#1a1a1a]"
    >
      <span className="text-slate-400 text-xs">Loading physics laboratory…</span>
    </div>
  ),
});

const ChemistryLab = dynamic(() => import("@/components/ChemistryLab"), {
  ssr: false,
  loading: () => (
    <div
      className="flex flex-col items-center justify-center h-full bg-[#f1f5f9]"
    >
      <span className="text-slate-500 text-xs">Loading chemistry laboratory…</span>
    </div>
  ),
});

type LabId = "physics" | "chemistry";

const LABS: { id: LabId; label: string; color: string; bg: string }[] = [
  { id: "physics", label: "Physics Lab", color: "#c8ff2e", bg: "#1a1a1a" },
  {
    id: "chemistry",
    label: "Chemistry Lab",
    color: "#34d399",
    bg: "#f1f5f9",
  },
];

export default function RealisticLabViewer() {
  const [activeLab, setActiveLab] = useState<LabId>("physics");
  const active = LABS.find((l) => l.id === activeLab)!;

  return (
    <div className="relative h-screen w-full overflow-hidden bg-[#9caeb8]">
      {/* Left column: branding + lab selector */}
      <div className="absolute left-6 top-6 z-30 flex flex-col gap-3">
        <div className="rounded-xl border border-white/20 bg-slate-950/80 px-5 py-4 text-white backdrop-blur shadow-xl">
          <p className="text-xs font-semibold tracking-[0.2em] text-cyan-300">
            PRITHVI LAB
          </p>
          <p className="mt-1 text-lg font-bold">{active.label}</p>
          <p className="mt-1 text-xs text-slate-300">
            Interactive 3D Environment
          </p>
        </div>

        <div className="flex gap-2">
          {LABS.map((lab) => (
            <button
              key={lab.id}
              type="button"
              onClick={() => setActiveLab(lab.id)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition-all ${
                activeLab === lab.id
                  ? `bg-white text-[#161616] border-white shadow-md`
                  : `bg-slate-950/60 text-slate-200 border-slate-500/40`
              }`}
              style={{ color: lab.color }}
              aria-pressed={activeLab === lab.id}
            >
              {lab.label}
            </button>
          ))}
        </div>
      </div>

      {/* Active 3D lab scene */}
      {activeLab === "physics" ? <PhysicsLab /> : <ChemistryLab />}

      {/* Bottom-left: controls hint */}
      <div className="pointer-events-none absolute bottom-6 left-6 z-30 rounded-lg bg-slate-950/85 px-4 py-2 text-xs text-slate-300 backdrop-blur">
        Drag: Rotate · Scroll: Zoom · Right-click: Pan
      </div>
    </div>
  );
}
