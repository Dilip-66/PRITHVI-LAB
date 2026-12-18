import { Kicker, Seal } from "./ui";

export function Partnership() {
  return (
    <section className="partnership" id="partnership">
      <div className="container">
        <div className="partner-card">
          <span className="partner-cloud" aria-hidden="true" />

          <div className="partner-copy">
            <Kicker rotate="-4deg">PARTNER WITH US</Kicker>
            <h2 className="partner-title">
              PARTNER WITH US <span className="script">for</span> SCHOOLS, DISTRICTS,
              <span className="script"> and</span> SCIENCE EDUCATORS
            </h2>
            <a className="btn-lime partner-cta" href="#waitlist">
              <span className="btn-lime-label">GET IN TOUCH</span>
              <Seal />
            </a>
          </div>
        </div>
      </div>
    </section>
  );
}
