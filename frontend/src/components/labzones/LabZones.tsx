"use client";

import Link from "next/link";
import { Wordmark } from "../landing/Header";
import ModelViewer from "./ModelViewer";

const ZONES = [
  {
    id: "physics",
    badge: "01",
    kicker: "Zone 01 · Physics",
    title: "PHYSICS LAB",
    description:
      "Explore motion, forces, energy, electricity and the laws that govern our world — with real instruments, real predictions and honest evidence.",
    button: "Enter the physics lab",
    href: "/labzones/physics",
    artFile: "pendulum.glb",
    className: "lab-zone--physics",
  },
  {
    id: "chemistry",
    badge: "02",
    kicker: "Zone 02 · Chemistry",
    title: "CHEMISTRY LAB",
    description:
      "Discover atoms, molecules, elements, reactions and the science of matter — from particle arrangements to full molecular models.",
    button: "Enter the chemistry lab",
    href: "/labzones/chemistry",
    artFile: "erlenmeyer-flask.glb",
    className: "lab-zone--chemistry",
  },
  {
    id: "mathematics",
    badge: "03",
    kicker: "Zone 03 · Mathematics",
    title: "MATHEMATICS LAB",
    description:
      "Explore geometry, algebra, patterns, graphs and mathematical concepts visually — equations you can see, touch and orbit.",
    button: "Enter the mathematics lab",
    href: "/labzones/math",
    artFile: "atomic-orbitals.glb",
    className: "lab-zone--mathematics",
  },
] as const;

function ZoneTitle({ title }: { title: string }) {
  const [main, accent] = title.split(" ");
  return (
    <h2 className="lab-zone-title">
      {main} <span className="accent">{accent}</span>
    </h2>
  );
}

export default function LabZones() {
  return (
    <div className="lab-page">
      <header className="lab-topbar">
        <Link className="lab-logo-pill" href="/" aria-label="PRITHVIX home">
          <Wordmark />
        </Link>
        <Link className="lab-topbar-back" href="/">
          ← Back to home
        </Link>
      </header>

      <div className="lab-heading">
        <span className="lab-kicker">Choose your lab</span>
        <h1>
          START <span className="script">discovering</span>
        </h1>
        <p>
          Three immersive worlds — Physics, Chemistry and Mathematics — one
          method. Predict first, experiment honestly, keep the evidence. Pick a
          zone and step inside.
        </p>
      </div>

      <div className="lab-zones">
        {ZONES.map((zone) => (
          <article key={zone.id} className={`lab-zone ${zone.className}`}>
            <div className="lab-zone-art">
              <span className="lab-zone-badge">{zone.badge}</span>
              <ModelViewer file={zone.artFile} autoRotate height={200} />
            </div>
            <div className="lab-zone-body">
              <span className="lab-zone-kicker">{zone.kicker}</span>
              <ZoneTitle title={zone.title} />
              <p className="lab-zone-desc">{zone.description}</p>
              <div className="lab-zone-foot">
                <Link className="btn-lime" href={zone.href}>
                  <span className="btn-lime-label">{zone.button}</span>
                </Link>
              </div>
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}
