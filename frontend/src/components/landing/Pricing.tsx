import { assets } from "@/lib/assets";
import { Kicker, Spark, WaitlistButton } from "./ui";
import { WAITLIST_URL } from "@/lib/assets";

const PLANS = [
  {
    name: "CLASSROOM",
    tagline: "For a single teacher and one class trying the lab.",
    price: "$0",
    period: "forever",
    cta: "START FREE",
    features: [
      "1 active classroom session",
      "Up to 20 students per session",
      "Full pendulum lab — theory, simulation and trials",
      "Immutable evidence for every experiment",
      "Community support",
    ],
    featured: false,
  },
  {
    name: "SCHOOL",
    tagline: "For departments running science across sections.",
    price: "Custom",
    period: "per school / year",
    cta: "TALK TO US",
    features: [
      "Unlimited sessions and students",
      "Groups, leaders and teacher-review grants",
      "Immutable revision history for every class",
      "Multi-section support and admin controls",
      "Onboarding for your science department",
      "Priority support",
    ],
    featured: true,
  },
  {
    name: "DISTRICT",
    tagline: "For districts rolling the lab out at scale.",
    price: "Custom",
    period: "per district / year",
    cta: "TALK TO US",
    features: [
      "Everything in School",
      "District-wide rollout and analytics",
      "Curriculum-alignment workshops",
      "Dedicated success manager",
      "SSO and rostering on request",
    ],
    featured: false,
  },
];

function CheckIcon() {
  return (
    <span className="price-check" aria-hidden="true">
      <svg viewBox="0 0 20 20" fill="none">
        <path d="M4 10.5 8 14.5 16 5.5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </span>
  );
}

export function Pricing() {
  return (
    <section className="pricing texture" id="pricing">
      <div className="container">
        <div className="pricing-head">
          <Kicker variant="blob" rotate="-3deg">
            PRICING
          </Kicker>
          <h2 className="section-title">
            CHOOSE YOUR WAY INTO THE
            <span className="plate plate-levelup">
              <Spark />
              LAB
            </span>
          </h2>
        </div>

        <div className="pricing-grid">
          {PLANS.map((plan) => (
            <article
              key={plan.name}
              className={`price-card ${plan.featured ? "is-featured" : ""}`}
              style={plan.featured ? { WebkitMaskImage: `url(${assets.pricingMask})`, maskImage: `url(${assets.pricingMask})` } : undefined}
            >
              <div className="price-inner">
                <h3>{plan.name}</h3>
                <p className="price-tagline">{plan.tagline}</p>
                <div className="price-amount">
                  <span className="price-value">{plan.price}</span>
                  <span className="price-period">{plan.period}</span>
                </div>

                {plan.featured ? (
                  <WaitlistButton className="price-cta">{plan.cta}</WaitlistButton>
                ) : (
                  <a className="btn-outline price-cta" href={WAITLIST_URL}>
                    {plan.cta}
                  </a>
                )}

                <ul className="price-features">
                  {plan.features.map((feature) => (
                    <li key={feature}>
                      <CheckIcon />
                      {feature}
                    </li>
                  ))}
                </ul>
              </div>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
