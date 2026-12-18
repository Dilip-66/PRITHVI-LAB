"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { getGroupToken, getStudentToken, ApiError } from "@/lib/api";
import { studentExperiment } from "@/lib/student/student-api";
import type { StudentExperiment } from "@/lib/student/student-types";
import { ErrorState, LoadingState, StatusBadge } from "@/components/common/States";

const EQUIPMENT_PANEL: Record<string, { title: string; items: string[]; note: string }> = {
  "simple-pendulum": {
    title: "Simple Pendulum Kit",
    items: ["Pendulum bob set", "Braided string", "Retort stand & clamp", "Metre scale", "Digital stopwatch", "Release-angle guide"],
    note: "Available through the shared equipment network — ask your teacher whether your class has booked it.",
  },
  "vernier-micrometer": {
    title: "Vernier Calipers Kit",
    items: ["Vernier calipers (0.02 mm)", "Micrometer screw gauge", "Calibrated cylinder set", "Circumference ribbon", "Zero-error practice card"],
    note: "Available through the shared equipment network — ask your teacher whether your class has booked it.",
  },
  "solution-calorimetry-neutralization": {
    title: "Calorimetry bench",
    items: ["Dewar calorimeter", "PTFE stirrer", "Thermistor probe", "Volumetric pipette", "NaOH + HCl"],
    note: "Chemistry bench kit — onboarding to the shared network. Ask your teacher what your school already has.",
  },
  "bisection-method-root-convergence": {
    title: "Coordinate Geometry Kit",
    items: ["Coordinate grid boards", "Magnetic plot markers", "Function cards", "Graph sheets"],
    note: "Available through the shared equipment network — ask your teacher whether your class has booked it.",
  },
};

export default function StudentExperimentDetailPage({ params }: { params: Promise<{ experimentId: string }> }) {
  const { experimentId } = use(params);
  const router = useRouter();
  const [experiment, setExperiment] = useState<StudentExperiment | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!getGroupToken() && !getStudentToken()) {
      router.replace("/student/login");
      return;
    }
    studentExperiment(experimentId)
      .then(setExperiment)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not open the experiment."));
  }, [experimentId, router]);

  if (error) {
    return (
      <div className="t-content">
        <ErrorState title="Experiment unavailable" message={error} onRetry={() => window.location.reload()} />
      </div>
    );
  }

  if (!experiment) {
    return <div className="t-content"><LoadingState label="Opening the experiment…" /></div>;
  }

  const hasAccount = typeof window !== "undefined" && Boolean(getStudentToken());
  const workspaceHref = experiment.attempt_id ? `/workspace/${experiment.attempt_id}` : hasAccount ? "/join" : "/workspace/new";

  return (
    <div className="t-content" style={{ maxWidth: 980 }}>
      <Link href="/student/experiments" className="t-help" style={{ textDecoration: "none" }}>← All experiments</Link>

      <section
        style={{
          background: "var(--ink)", border: "1.5px solid var(--ink)", borderRadius: 20,
          padding: "clamp(20px, 3vw, 30px)", marginTop: 14, boxShadow: "0 8px 0 rgba(22,22,22,0.85)",
          display: "flex", justifyContent: "space-between", alignItems: "flex-end", gap: 18, flexWrap: "wrap",
        }}
      >
        <div style={{ maxWidth: "58ch" }}>
          <span className="t-side-kicker" style={{ borderColor: "var(--lime)", color: "var(--lime)" }}>
            {experiment.subject.toUpperCase()} · CLASS {experiment.grade} · {experiment.topic.toUpperCase()}
          </span>
          <h1 style={{ fontFamily: "var(--font-display)", fontWeight: 400, fontSize: "clamp(30px, 4.4vw, 52px)", color: "var(--cream)", margin: "12px 0 0", lineHeight: 0.95, textTransform: "uppercase" }}>
            {experiment.title}
          </h1>
          <p style={{ color: "rgba(247,246,240,0.78)", margin: "12px 0 0", fontSize: 14.5, lineHeight: 1.55 }}>
            {experiment.description}
          </p>
        </div>
        {experiment.is_assigned ? (
          <Link className="t-btn" href={workspaceHref} style={{ background: "var(--lime)", fontSize: 15 }}>
            {hasAccount ? "Enter the investigation →" : experiment.attempt_status === "not_started" ? "Start investigation →" : "Continue investigation →"}
          </Link>
        ) : (
          <Link className="t-btn t-btn--ink" href={experiment.route}>Open the lab →</Link>
        )}
      </section>

      <div className="t-grid-3" style={{ marginTop: 18 }}>
        <div className="t-card">
          <div className="t-label">Learning objective</div>
          <p style={{ margin: 0, fontSize: 14, lineHeight: 1.6 }}>{experiment.learning_objective}</p>
        </div>
        <div className="t-card">
          <div className="t-label">Time needed</div>
          <p style={{ margin: 0, fontFamily: "var(--font-display)", fontSize: 34, lineHeight: 1 }}>{experiment.duration_minutes}<span style={{ fontSize: 16, marginLeft: 6 }}>min</span></p>
          <p className="t-help" style={{ margin: 0 }}>Per group investigation cycle</p>
        </div>
        <div className="t-card">
          <div className="t-label">Group size</div>
          <p style={{ margin: 0, fontFamily: "var(--font-display)", fontSize: 34, lineHeight: 1 }}>{experiment.member_count ?? "4"}</p>
          <p className="t-help" style={{ margin: 0 }}>Members in your group</p>
        </div>
      </div>

      <div className="t-grid-2" style={{ marginTop: 14 }}>
        <div className="t-card">
          <div className="t-label">Apparatus</div>
          <ul style={{ margin: "8px 0 0", paddingLeft: 18, fontSize: 13.5, lineHeight: 1.8 }}>
            {experiment.apparatus.map((item) => <li key={item}>{item}</li>)}
          </ul>
        </div>
        <div className="t-card">
          <div className="t-label">How it works</div>
          <ol style={{ margin: "8px 0 0", paddingLeft: 18, fontSize: 13.5, lineHeight: 1.7 }}>
            <li>Read the brief and discuss your prediction as a group.</li>
            <li>Commit one hypothesis and record it — it stays as evidence.</li>
            <li>Run the virtual workbench, then measure on the bench.</li>
            <li>Compare theory, simulation and measurement; explain any gap.</li>
            <li>Submit. Your teacher reviews your recorded evidence.</li>
          </ol>
        </div>
      </div>

      {EQUIPMENT_PANEL[experimentId] ? (
        <section className="t-card" style={{ marginTop: 14 }} aria-label="Equipment required">
          <div style={{ display: "flex", justifyContent: "space-between", gap: 12, alignItems: "center", flexWrap: "wrap" }}>
            <div className="t-label" style={{ margin: 0 }}>Equipment required</div>
            <span className="t-chip t-chip--lime" style={{ fontSize: 10.5 }}>SHARED KIT NETWORK</span>
          </div>
          <p style={{ margin: "10px 0 4px", fontWeight: 800, fontSize: 15 }}>{EQUIPMENT_PANEL[experimentId].title}</p>
          <ul style={{ margin: "6px 0 0", paddingLeft: 18, fontSize: 13.5, lineHeight: 1.8, columns: 2 }}>
            {EQUIPMENT_PANEL[experimentId].items.map((item) => <li key={item}>{item}</li>)}
          </ul>
          <p className="t-help" style={{ margin: "10px 0 0" }}>{EQUIPMENT_PANEL[experimentId].note}</p>
        </section>
      ) : null}

      <div className="t-grid-2" style={{ marginTop: 14 }}>
        <div className="t-card">
          <div className="t-label">Experiment status</div>
          <div style={{ display: "flex", gap: 10, alignItems: "center", marginTop: 8 }}>
            <StatusBadge status={experiment.is_assigned ? experiment.attempt_status ?? "not_started" : "available"} />
            {experiment.is_assigned && <span className="t-help">assigned by your teacher</span>}
          </div>
          {experiment.is_assigned && (
            <div style={{ marginTop: 12 }}>
              <div role="progressbar" aria-valuenow={experiment.progress_percent} aria-valuemin={0} aria-valuemax={100} aria-label="Progress through this experiment"
                style={{ height: 10, borderRadius: 999, background: "rgba(22,22,22,0.12)", overflow: "hidden" }}>
                <div style={{ width: `${experiment.progress_percent}%`, height: "100%", background: "var(--lime)", borderRight: "1.5px solid var(--ink)" }} />
              </div>
              <p className="t-help" style={{ margin: "6px 0 0" }}>{experiment.progress_percent}% of required evidence recorded</p>
            </div>
          )}
        </div>
        <div className="t-card">
          <div className="t-label">Learning resources</div>
          <p className="t-help" style={{ margin: "6px 0 10px" }}>Method, formulas and a worked example for this exact experiment.</p>
          {experiment.theory_route && (
            <Link className="t-btn t-btn--ghost t-btn--sm" href={experiment.theory_route}>Theory & method →</Link>
          )}
          <div style={{ marginTop: 10 }}>
            <Link className="t-btn t-btn--ghost t-btn--sm" href="/student/resources">All resources →</Link>
          </div>
        </div>
      </div>
    </div>
  );
}
