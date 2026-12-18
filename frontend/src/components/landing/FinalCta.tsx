/* eslint-disable @next/next/no-img-element */
import { assets } from "@/lib/assets";
import { Spark, WaitlistButton } from "./ui";

export function FinalCta() {
  return (
    <section className="final-cta texture" id="waitlist">
      <div className="final-stickers" aria-hidden="true">
        <img className="final-sticker fs-1" src={assets.stickers.vanGreen} alt="" loading="eager" />
        <img className="final-sticker fs-2" src={assets.stickers.cap} alt="" loading="eager" />
        <img className="final-sticker fs-3" src={assets.stickers.bolt} alt="" loading="eager" />
        <img className="final-sticker fs-4" src={assets.stickers.cup} alt="" loading="eager" />
        <img className="final-sticker fs-5" src={assets.stickers.trophy} alt="" loading="eager" />
        <img className="final-sticker fs-6" src={assets.stickers.bite} alt="" loading="eager" />
        <span className="final-spark fs-7" aria-hidden="true">
          <Spark />
        </span>
      </div>

      <div className="container final-inner">
        <div className="cta-cloud">
          <h2 className="cta-title">
            BE THE <span className="script">first</span> TO
            <span className="plate plate-krack-big">
              <Spark />
              STEP IN
            </span>
          </h2>
          <WaitlistButton className="cta-btn" />
          <div className="cta-portals" aria-label="PRITHVI LAB portals">
            <a className="btn-outline cta-portal-btn" href="/teacher">Enter teacher portal →</a>
            <a className="btn-outline cta-portal-btn" href="/student/signup">Enter student portal →</a>
          </div>
        </div>
      </div>
    </section>
  );
}
