import { Kicker, Seal } from "./ui";

export function EquipmentNetwork() {
  return (
    <section className="equipment-network" id="equipment" aria-label="Shared kit network">
      <div className="container equipment-network-inner">
        {/* ── Left: story ─────────────────────────────── */}
        <div className="en-copy">
          <Kicker rotate="-3deg">SHARED KIT NETWORK</Kicker>
          <h2 className="en-title">
            ONE KIT.<br />
            <span className="script">many</span> SCHOOLS.
          </h2>
          <p className="en-lede">
            Not every school has every bench. PRITHVI LAB runs a shared equipment
            network — partner hubs kit the experiments, schools book the kits,
            and every handover is tracked from request to inspection to release.
          </p>
          <ul className="en-bullets">
            <li><span className="en-tick" aria-hidden="true">✓</span>Real physical kits at Bengaluru Hub A &amp; B — pendulum, metrology, electricity, titration and more</li>
            <li><span className="en-tick" aria-hidden="true">✓</span>Availability computed from inspection, condition and confirmed bookings — never from a badge</li>
            <li><span className="en-tick" aria-hidden="true">✓</span>Request → approve → prepare → dispatch → receive → return → inspect → released again</li>
          </ul>
          <div className="en-actions">
            <a className="btn-lime" href="/login?next=/school/equipment">
              <span className="btn-lime-label">STAFF SIGN IN TO BOOK</span>
              <Seal />
            </a>
            <a className="en-secondary" href="#waitlist">Get your school on the network →</a>
          </div>
        </div>

        {/* ── Right: passport card ───────────────────── */}
        <div className="en-passport" aria-hidden="true">
          <div className="en-passport-head">
            <span className="en-passport-kicker">KIT PASSPORT</span>
          </div>
          <div className="en-passport-body">
            <PassportRow
              code="KIT-PHY-001"
              name="Simple Pendulum Kit"
              hub="Bengaluru Hub A"
              state="ok"
              detail="Available · 6/6 components · inspection passed"
            />
            <PassportRow
              code="KIT-CHM-001"
              name="Acid–Base Titration Kit"
              hub="Bengaluru Hub A"
              state="ok"
              detail="Available · 7/7 components · inspection passed"
            />
            <PassportRow
              code="KIT-CHM-002"
              name="Conservation of Mass Kit"
              hub="Bengaluru Hub A"
              state="blocked"
              detail="Pending inspection · cannot be booked yet"
            />
            <div className="en-passport-foot">
              <span className="en-foot-dot" />
              Every kit — booking, handover, inspection, release.
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

function PassportRow({ code, name, hub, state, detail }: { code: string; name: string; hub: string; state: "ok" | "blocked"; detail: string }) {
  return (
    <div className="en-passport-row">
      <span className={`en-dot ${state === "ok" ? "en-dot--ok" : "en-dot--blocked"}`} />
      <div className="en-passport-row-body">
        <div className="en-passport-row-top">
          <strong>{name}</strong>
          <span className="en-code">{code}</span>
        </div>
        <div className="en-passport-row-meta">{hub}</div>
        <div className="en-passport-row-detail">{detail}</div>
      </div>
    </div>
  );
}
