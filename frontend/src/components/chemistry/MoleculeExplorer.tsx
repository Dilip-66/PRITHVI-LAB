"use client";

import { useState } from "react";
import dynamic from "next/dynamic";

const ModelViewer = dynamic(() => import("@/components/labzones/ModelViewer"), {
  ssr: false,
  loading: () => <div style={{ height: 260 }} />,
});

const MOLECULES = [
  { id: "atom-model", label: "Atom", note: "Nucleus and electron orbits — the building block of everything" },
  { id: "bohr-model", label: "Bohr model", note: "Electron shells in the classic Bohr arrangement" },
  { id: "water-molecule", label: "Water (H₂O)", note: "Bent geometry, ~104.5° — why ice floats and life works" },
  { id: "co2-molecule", label: "CO₂", note: "Linear molecule — the greenhouse gas we measure every day" },
  { id: "benzene-molecule", label: "Benzene (C₆H₆)", note: "A hexagon of carbons with delocalized electrons" },
  { id: "caffeine-molecule", label: "Caffeine (C₈H₁₀N₄O₂)", note: "The molecule keeping this classroom awake" },
] as const;

type MoleculeId = (typeof MOLECULES)[number]["id"];

export default function MoleculeExplorer() {
  const [active, setActive] = useState<MoleculeId>("water-molecule");
  const current = MOLECULES.find((m) => m.id === active)!;

  return (
    <div className="lab-panel" style={{ borderColor: "rgba(74,222,128,0.35)" }}>
      <h3 className="lab-panel-title" style={{ color: "var(--subject)" }}>
        Molecule Explorer
      </h3>
      <p style={{ margin: "0 0 14px", color: "rgba(22,22,22,0.75)", fontSize: 14 }}>
        Drag to orbit. Pick a molecule — see its shape before you memorise its
        formula.
      </p>
      <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginBottom: 14 }}>
        {MOLECULES.map((molecule) => (
          <button
            key={molecule.id}
            type="button"
            onClick={() => setActive(molecule.id)}
            className="lab-btn lab-btn--ghost"
            style={{
              padding: "8px 14px",
              fontSize: 13,
              borderColor: active === molecule.id ? "#15803d" : "rgba(22,22,22,0.35)",
              color: active === molecule.id ? "#15803d" : undefined,
              background: active === molecule.id ? "rgba(34,197,94,0.14)" : undefined,
            }}
            aria-pressed={active === molecule.id}
          >
            {molecule.label}
          </button>
        ))}
      </div>
      <div
        style={{
          borderRadius: 14,
          background: "radial-gradient(circle at 50% 45%, rgba(34,197,94,0.10), #ffffff 75%)",
          border: "1px solid rgba(22,22,22,0.14)",
        }}
      >
        <ModelViewer file={`${current.id}.glb`} height={280} />
      </div>
      <p style={{ margin: "12px 0 0", fontSize: 14, color: "rgba(22,22,22,0.75)" }}>
        <strong>{current.label}</strong> — {current.note}
      </p>
    </div>
  );
}
