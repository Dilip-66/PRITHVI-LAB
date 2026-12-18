/* eslint-disable @next/next/no-img-element */
"use client";

import { useState } from "react";
import { assets } from "@/lib/assets";
import { Kicker, Spark, WaitlistButton } from "./ui";

type Tab = {
  label: string;
  heading: React.ReactNode;
  description: string;
  bullets: string[];
  image: string;
  sticker: "book" | "trophy" | "sparkles";
};

const TABS: Tab[] = [
  {
    label: "Immersive 3D Lab",
    heading: (
      <>
        STEP INSIDE <span className="script">the lab</span>
      </>
    ),
    description:
      "A fully interactive 3D science laboratory that runs in the browser — students orbit the bench, inspect the models and learn by doing, not by watching.",
    bullets: [
      "Realistic and cozy lab environments, straight in the browser",
      "51 curated 3D assets — molecules, glassware, magnets, astronomy dioramas",
      "No installs, no lab budget — runs on the laptops schools already have",
    ],
    image: assets.features.lab,
    sticker: "book",
  },
  {
    label: "Prediction-First Experiments",
    heading: (
      <>
        PREDICT <span className="script">first</span>, THEN TRY
      </>
    ),
    description:
      "Every experiment starts with a committed prediction — so curiosity, not luck, drives the scientific method.",
    bullets: [
      "Pendulum lab: theory, simulation and physical trials compared side by side",
      "Capture real measurements — length, time, oscillations — never retyped",
      "Immutable evidence: corrections become revisions, never rewrites",
    ],
    image: assets.features.predict,
    sticker: "trophy",
  },
  {
    label: "Classrooms & Review",
    heading: (
      <>
        A LAB FOR <span className="script">every</span> CLASSROOM
      </>
    ),
    description:
      "Teachers open a session, students join with a short-lived code, and everyone works in groups with real accountability.",
    bullets: [
      "Teacher-owned sessions with short-lived join codes — raw codes never stored",
      "Groups with leaders; experiments are owned by the group",
      "Revocable teacher-review grants, scoped to a session or a single experiment",
    ],
    image: assets.features.classroom,
    sticker: "sparkles",
  },
];

function StickerSeal({ kind }: { kind: Tab["sticker"] }) {
  if (kind === "trophy") {
    return <img className="feature-sticker feature-sticker-img" src={assets.stickers.trophy} alt="" aria-hidden="true" />;
  }
  if (kind === "sparkles") {
    return (
      <span className="feature-sticker feature-sticker-spark">
        <Spark />
      </span>
    );
  }
  return (
    <span className="feature-sticker feature-sticker-book">
      <svg viewBox="0 0 32 32" fill="none" aria-hidden="true">
        <path
          d="M6 8c4-1.5 7.5-1 10 1 2.5-2 6-2.5 10-1v16c-4-1.5-7.5-1-10 1-2.5-2-6-2.5-10-1V8Z"
          stroke="#161616"
          strokeWidth="1.8"
          strokeLinejoin="round"
        />
        <path d="M16 9v16" stroke="#161616" strokeWidth="1.8" />
      </svg>
    </span>
  );
}

function FeaturePanel({ index }: { index: number }) {
  const [active, setActive] = useState(index);
  const tab = TABS[active];

  return (
    <article className={`feature-panel feature-panel-${index + 1}`}>
      <div className="feature-tabs" role="tablist" aria-label="PRITHVIX features">
        {TABS.map((item, itemIndex) => (
          <button
            key={item.label}
            type="button"
            role="tab"
            aria-selected={itemIndex === active}
            className={`feature-tab ${itemIndex === active ? "is-active" : ""}`}
            onClick={() => setActive(itemIndex)}
          >
            {item.label}
          </button>
        ))}
      </div>

      <div className="feature-body">
        <div className="feature-copy">
          <h3 className="feature-heading">{tab.heading}</h3>
          <p className="feature-description">{tab.description}</p>
          <ul className="feature-list">
            {tab.bullets.map((bullet) => (
              <li key={bullet}>
                <span className="feature-check" aria-hidden="true">
                  <svg viewBox="0 0 20 20" fill="none">
                    <path d="M4 10.5 8 14.5 16 5.5" stroke="#161616" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                </span>
                {bullet}
              </li>
            ))}
          </ul>
          <WaitlistButton className="btn-lime-dark" href="#waitlist" />
        </div>

        <div className="feature-media">
          <div className="feature-photo">
            <img src={tab.image} alt={tab.label} loading="eager" />
          </div>
          <StickerSeal kind={tab.sticker} />
        </div>
      </div>
    </article>
  );
}

export function Features() {
  return (
    <section className="features texture" id="features">
      <div className="container">
        <div className="features-head">
          <Kicker rotate="-3deg">WHAT PRITHVIX DOES</Kicker>
          <h2 className="section-title">
            HOW THE <span className="script">lab</span> WORKS
          </h2>
        </div>

        <div className="feature-stack">
          {TABS.map((tab, index) => (
            <FeaturePanel key={tab.label} index={index} />
          ))}
        </div>
      </div>
    </section>
  );
}
