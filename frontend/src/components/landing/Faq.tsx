/* eslint-disable @next/next/no-img-element */
"use client";

import { useState } from "react";
import { assets } from "@/lib/assets";
import { Kicker, Spark } from "./ui";

const ITEMS = [
  {
    q: "What is PRITHVIX, exactly?",
    a: "PRITHVIX (PRITHVI LAB) is a virtual science laboratory for schools. Students walk through a realistic 3D lab in the browser and run guided experiments the way real scientists do — prediction, simulation, measurement and comparison. No equipment, no budget, no problem.",
  },
  {
    q: "Which experiments are live today?",
    a: "The pendulum lab is complete end to end — theory, simulation and physical trials, with immutable revisions and teacher review. It is already wired into the classroom platform. More experiments are actively in development and plug into the same evidence-first engine.",
  },
  {
    q: "What does a teacher need to run a class?",
    a: "One laptop and a browser. Open a session, share the short-lived join code, split the class into groups with leaders, and review each group’s evidence when they submit. Codes expire on their own — you never distribute a permanent key.",
  },
  {
    q: "How is student data handled?",
    a: "Classroom data stays scoped to its session. Raw join codes are never stored — only keyed digests. Physical measurements are immutable: corrections are recorded as new revisions, so evidence is never silently rewritten, and mistakes stay visible as part of honest learning.",
  },
  {
    q: "Can our whole school or district pilot this?",
    a: "Yes. We run guided pilots with departments, schools and districts — setup, onboarding and teacher training included, planned around your academic calendar. Reach out through the partnership section and we’ll put a plan together.",
  },
];

export function Faq() {
  const [open, setOpen] = useState(0);

  return (
    <section className="faq texture" id="faq">
      <div className="container faq-grid">
        <div className="faq-intro">
          <Kicker variant="blob" rotate="-4deg">
            FAQ
          </Kicker>
          <h2 className="faq-title">
            BEFORE YOU
            <span className="plate plate-krack">
              <Spark />
              ASK
            </span>
          </h2>

          <div className="faq-mascot-wrap">
            <img src={assets.faqMascot} alt="" aria-hidden="true" loading="eager" />
            <span className="faq-mascot-tag">
              still <span className="script">curious?</span>
            </span>
          </div>
        </div>

        <div className="faq-list">
          {ITEMS.map((item, index) => {
            const isOpen = index === open;
            return (
              <div key={item.q} className={`faq-item ${isOpen ? "is-open" : ""}`}>
                <button
                  type="button"
                  aria-expanded={isOpen}
                  onClick={() => setOpen(isOpen ? -1 : index)}
                >
                  <span>{item.q}</span>
                  <span className="faq-plus" aria-hidden="true">
                    <svg viewBox="0 0 24 24" fill="none">
                      <path d="M12 5v14M5 12h14" stroke="#161616" strokeWidth="2" strokeLinecap="round" />
                    </svg>
                  </span>
                </button>
                <div className="faq-answer">
                  <div>
                    <p>{item.a}</p>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
