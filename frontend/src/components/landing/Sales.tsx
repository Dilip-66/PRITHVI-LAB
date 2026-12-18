import { Spark, WaitlistButton } from "./ui";

function FlaskIcon() {
  return (
    <svg viewBox="0 0 32 32" fill="none" aria-hidden="true">
      <path
        d="M13 4h6M15 4v8l-6.5 11.5A4 4 0 0 0 12 29h8a4 4 0 0 0 3.5-5.5L17 12V4"
        stroke="#F7F6F0"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path d="M11.5 21h9" stroke="#F7F6F0" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
}

function HourglassIcon() {
  return (
    <svg viewBox="0 0 32 32" fill="none" aria-hidden="true">
      <path
        d="M9 4h14M9 28h14M11 4v4c0 3 2 5 5 6-3 1-5 3-5 6v4M21 4v4c0 3-2 5-5 6 3 1 5 3 5 6v4"
        stroke="#F7F6F0"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function Sales() {
  return (
    <section className="sales texture" id="why">
      <div className="container">
        <div className="sales-title-wrap">
          <h2 className="sales-title">
            <span>SCIENCE ISN&apos;T</span>
            <span>
              <span className="strike">A SUBJECT.</span>
            </span>
          </h2>
          <span className="plate plate-notcash" aria-hidden="true">
            <Spark />
            A PRACTICE
          </span>
        </div>

        <div className="sales-cards" style={{ marginTop: 0 }}>
          <article className="sales-card sales-card-1">
            <span className="sales-card-icon">
              <FlaskIcon />
            </span>
            <h3>
              BEYOND THE <span className="script">textbook</span>
            </h3>
            <p>
              The parts a textbook can&apos;t show you — forming a hypothesis, designing the
              trial, reading the data, and understanding why the numbers behave the way they do.
            </p>
          </article>

          <article className="sales-card sales-card-2">
            <span className="sales-card-icon">
              <HourglassIcon />
            </span>
            <h3>
              CURIOSITY
              <br />
              CAN&apos;T <span className="script">wait</span>
            </h3>
            <p>
              PRITHVIX puts a real laboratory on every screen — predict first, experiment freely,
              and watch theory meet measured reality, live in the lesson.
            </p>
          </article>
        </div>

        <div className="sales-cta">
          <WaitlistButton />
        </div>
      </div>
    </section>
  );
}
