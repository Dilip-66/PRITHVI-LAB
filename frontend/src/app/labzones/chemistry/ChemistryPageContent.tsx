"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { Wordmark } from "@/components/landing/Header";
import ExperimentCatalogue, {
  type CatalogueItem,
} from "@/components/labzones/ExperimentCatalogue";
import ParticleSim from "@/components/chemistry/ParticleSim";
import MoleculeExplorer from "@/components/chemistry/MoleculeExplorer";

const ChemistryLab = dynamic(() => import("@/components/ChemistryLab"), {
  ssr: false,
  loading: () => (
    <div
      style={{
        height: "100%",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        color: "rgba(22,22,22,0.65)",
      }}
    >
      Loading the chemistry lab…
    </div>
  ),
});

const CHEMISTRY_EXPERIMENTS: CatalogueItem[] = [
  {
    name: "States of Matter",
    description:
      "Heat a box of particles from solid to liquid to gas and watch arrangement, freedom and speed change — interactive on this page.",
    status: "live",
    href: "#states-of-matter",
    level: "Grades 6–9 · Matter",
    icon: "molecule",
  },
  {
    name: "Molecule Explorer",
    description:
      "Orbit real ball-and-stick models — atoms, water, carbon dioxide and benzene — and see how structure gives rise to properties.",
    status: "live",
    href: "#molecule-explorer",
    level: "Grades 7–12 · Atomic structure",
    icon: "atom",
  },
  {
    name: "Enthalpy of Neutralization",
    description:
      "Drop acid into base inside a vacuum-insulated Dewar, read the adiabatic temperature rise with a thermistor, and regress ΔT against moles to extract ΔH_neut — with equilibration, stirring and extrapolation sub-steps built in.",
    status: "live",
    href: "/labzones/chemistry/calorimetry",
    level: "Grades 9–12 · Physical chemistry",
    icon: "flask",
  },
  {
    name: "Acids & Bases",
    description:
      "Titrate a mystery acid with a known base, watch the end-point colour change and compute concentration from your own data.",
    status: "soon",
    level: "Grades 9–12 · Reactions",
    icon: "flask",
  },
  {
    name: "Mole Reaction Simulator",
    description:
      "Mix reactants, limit the limiting reagent and measure what is left over — the mole concept, experienced not memorised.",
    status: "soon",
    level: "Grades 10–12 · Stoichiometry",
    icon: "sigma",
  },
  {
    name: "Gas Laws",
    description:
      "Pressure, volume and temperature — predict what happens to a trapped gas, then test it in the virtual chamber.",
    status: "soon",
    level: "Grades 9–11 · Gases",
    icon: "orbit",
  },
  {
    name: "Periodic Patterns",
    description:
      "Navigate the periodic table and connect electron structure to reactivity, radius and ionisation energy.",
    status: "soon",
    level: "Grades 9–12 · The elements",
    icon: "shapes",
  },
];

export default function ChemistryPageContent() {
  return (
    <main className="subject-page subject-chemistry">
      <header className="lab-topbar">
        <Link className="lab-logo-pill" href="/" aria-label="PRITHVIX home">
          <Wordmark />
        </Link>
        <Link className="lab-topbar-back" href="/labzones">
          ← Lab Zones
        </Link>
      </header>

      <section
        className="subject-hero chemistry-hero"
        aria-label="Chemistry laboratory"
      >
        <div className="subject-hero-inner">
          <span className="subject-pill">Zone 02 · Chemistry</span>
          <h1 className="subject-title">
            CHEMISTRY<br />
            <span className="accent">LAB</span>
          </h1>
          <p className="subject-sub">
            Atoms, molecules, reactions and the science of matter — built on
            the same prediction-first, evidence-preserved method as the rest
            of PRITHVIX.
          </p>
        </div>
        <div style={{ alignSelf: "center", justifySelf: "center", width: "100%", maxWidth: 380 }}>
          <ChemistryLab />
        </div>
      </section>

      <section className="subject-section" id="experiments" aria-labelledby="chem-catalogue">
        <div className="catalogue-head">
          <div>
            <h2 className="catalogue-title" id="chem-catalogue">
              The experiments
            </h2>
            <p className="catalogue-sub">
              Interactive today, instrumented tomorrow — every card is honest
              about what is ready.
            </p>
          </div>
        </div>
        <ExperimentCatalogue items={CHEMISTRY_EXPERIMENTS} />
      </section>

      <section className="subject-section" id="states-of-matter" style={{ paddingTop: 0 }}>
        <ParticleSim />
      </section>

      <section className="subject-section" id="molecule-explorer" style={{ paddingTop: 0 }}>
        <MoleculeExplorer />
      </section>
    </main>
  );
}
