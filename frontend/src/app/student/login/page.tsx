import { Suspense } from "react";
import Link from "next/link";
import { Wordmark } from "@/components/landing/Header";
import { StudentAuthForm } from "@/components/auth/StudentAuthForm";

export const metadata = {
  title: "Student Sign In — PRITHVIX",
};

export default function StudentLoginPage() {
  return (
    <main className="subject-page" style={{ minHeight: "100vh" }}>
      <header className="lab-topbar">
        <Link className="lab-logo-pill" href="/" aria-label="PRITHVIX home">
          <Wordmark />
        </Link>
        <Link className="lab-topbar-back" href="/student/signup">← Create account</Link>
      </header>

      <div
        style={{
          flex: 1,
          display: "grid",
          gridTemplateColumns: "minmax(0, 1.05fr) minmax(320px, 420px)",
          gap: 24,
          alignItems: "center",
          width: "min(1120px, 100% - 40px)",
          margin: "0 auto",
          padding: "28px 0 64px",
        }}
        className="login-grid"
      >
        <section
          style={{
            background: "var(--ink)",
            borderRadius: 24,
            border: "2px solid var(--ink)",
            padding: "clamp(28px, 4vw, 52px)",
            color: "var(--cream)",
            position: "relative",
            overflow: "hidden",
            minHeight: 420,
            display: "flex",
            flexDirection: "column",
            gap: 18,
            boxShadow: "0 10px 0 rgba(22,22,22,0.35)",
          }}
        >
          <span className="t-side-kicker" style={{ alignSelf: "flex-start" }}>PRITHVI LAB · For Students</span>
          <h1
            style={{
              margin: 0,
              fontFamily: "var(--font-display)",
              fontWeight: 400,
              fontSize: "clamp(44px, 6vw, 84px)",
              lineHeight: 0.95,
              textTransform: "uppercase",
              color: "var(--cream)",
            }}
          >
            YOUR LAB<br />
            <span style={{ color: "var(--lime)" }}>IS READY</span><br />
            WHEN<br />
            YOU ARE<span style={{ color: "var(--orange)" }}>.</span>
          </h1>
          <p style={{ margin: 0, color: "rgba(247,246,240,0.78)", fontSize: 15, lineHeight: 1.6, maxWidth: "46ch" }}>
            Sign in once — your experiments, your notebooks and your teacher’s feedback follow you to every classroom you join.
          </p>
          <ul style={{ margin: "4px 0 0", padding: 0, listStyle: "none", display: "flex", flexDirection: "column", gap: 10, fontSize: 13.5, color: "rgba(247,246,240,0.85)" }}>
            {[
              "One account, every classroom",
              "Assigned investigations land in your workspace",
              "Your progress is always yours to see",
            ].map((item) => (
              <li key={item} style={{ display: "flex", alignItems: "center", gap: 10 }}>
                <span aria-hidden="true" style={{ width: 18, height: 18, borderRadius: "50%", background: "var(--lime)", color: "var(--ink)", display: "grid", placeItems: "center", fontSize: 11, fontWeight: 900 }}>✓</span>
                {item}
              </li>
            ))}
          </ul>
        </section>

        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          <Suspense fallback={<div className="t-loading"><div className="t-spinner" /></div>}>
            <StudentAuthForm mode="login" />
          </Suspense>

        </div>
      </div>

      <style>{`@media (max-width: 900px) { .login-grid { grid-template-columns: 1fr !important; } }`}</style>
    </main>
  );
}
