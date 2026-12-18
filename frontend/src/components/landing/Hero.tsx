/* eslint-disable @next/next/no-img-element */
import { assets } from "@/lib/assets";
import { Spark, Seal, WaitlistButton } from "./ui";

export function Hero() {
  return (
    <section className="hero" id="top">
      <span className="hero-blob hero-blob-left" aria-hidden="true" />
      <span className="hero-blob hero-blob-right" aria-hidden="true" />
      <span className="hero-blob hero-blob-mid" aria-hidden="true" />

      <div className="container hero-inner">
        <div className="hero-badge">
          <span className="hero-badge-flower">
            <Spark />
          </span>
          <span>THE VIRTUAL SCIENCE LAB FOR SCHOOLS</span>
        </div>

        <h1 className="hero-title">
          <span className="hero-line">
            REAL LABS,
          </span>
          <span className="hero-line">
            REAL DATA,
          </span>
          <span className="hero-line hero-line-last">
            REAL <span className="script">science</span>
          </span>
        </h1>

        <img
          className="hero-mascot"
          src={assets.mascot}
          alt=""
          aria-hidden="true"
          width={269}
          height={296}
        />

        <WaitlistButton className="hero-cta" />
        <div className="hero-portals" aria-label="PRITHVI LAB portals">
          <a className="btn-outline" href="/teacher">For teachers →</a>
          <a className="btn-outline" href="/student/signup">For students →</a>
        </div>

        <div className="hero-cards" aria-label="What PRITHVIX does">
          {assets.heroCards.map((card, index) => (
            <figure
              key={card.caption}
              className="hero-card"
              style={
                {
                  "--rot": card.rot,
                  "--y": card.y,
                  "--i": index,
                } as React.CSSProperties
              }
            >
              <div className="hero-card-image">
                <img src={card.src} alt={card.caption} loading="eager" />
                <span className="hero-card-dots" aria-hidden="true" />
              </div>
              <figcaption className="hero-card-caption">{card.caption}</figcaption>
            </figure>
          ))}
        </div>
      </div>

      <div className="hero-seal" aria-hidden="true">
        <Seal label="P" className="seal-lg" />
        <p>
          made with <span className="script">curiosity</span>
        </p>
      </div>
    </section>
  );
}
