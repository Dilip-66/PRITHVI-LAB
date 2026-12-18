/* eslint-disable @next/next/no-img-element */
import { assets } from "@/lib/assets";
import { Scallop } from "./ui";

const QUOTES = [
  {
    quote: "No lab, no bench, no budget problem. Every student gets a full laboratory on the device schools already own.",
    name: "Equipment-optional",
    role: "runs in the browser, nothing to install",
    className: "quote-1",
  },
  {
    quote: "Students commit to a prediction before the first swing — so every result carries meaning, not luck.",
    name: "Prediction first",
    role: "hypothesis before every experiment",
    className: "quote-2",
  },
  {
    quote: "Every reading is preserved exactly as entered. Corrections become revisions, never rewrites.",
    name: "Honest evidence",
    role: "theory, simulation and trials stay separate",
    className: "quote-3",
  },
  {
    quote: "Open a session, share the short-lived code, split into groups — and review each group’s evidence when they’re done.",
    name: "Classrooms handled",
    role: "join codes, groups and teacher review",
    className: "quote-4",
  },
];

export function Testimonials() {
  return (
    <section className="testimonials" id="testimonials">
      <img className="testimonials-bg" src={assets.testimonialBg} alt="" aria-hidden="true" loading="eager" />
      <span className="testimonials-shade" aria-hidden="true" />
      <Scallop position="top" color="cream" />
      <Scallop position="bottom" color="cream" />

      <div className="container testimonials-inner">
        <h2 className="testimonials-title">
          BUILT FOR <span className="script">real</span> CLASSROOMS
        </h2>

        <div className="quote-row">
          {QUOTES.map((item) => (
            <figure key={item.name} className={`quote-card ${item.className}`}>
              <blockquote>&ldquo;{item.quote}&rdquo;</blockquote>
              <figcaption>
                <strong>{item.name}</strong>
                <span>{item.role}</span>
              </figcaption>
            </figure>
          ))}
        </div>
      </div>
    </section>
  );
}
