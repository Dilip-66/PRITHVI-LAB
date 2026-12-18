"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { createClassroom, ApiError } from "@/lib/api";

export default function NewClassroomPage() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [gradeLevel, setGradeLevel] = useState("9");
  const [academicYear, setAcademicYear] = useState("2026-27");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);

    if (!name.trim()) {
      setError("Classroom name is required.");
      return;
    }

    setBusy(true);
    try {
      const classroom = await createClassroom({
        name: name.trim(),
        grade_level: gradeLevel,
        academic_year: academicYear.trim(),
      });
      router.push(`/teacher/classrooms/${classroom.classroom_id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create the classroom.");
      setBusy(false);
    }
  };

  return (
    <div className="t-content" style={{ maxWidth: 720 }}>
      <Link href="/teacher/classrooms" className="t-help" style={{ textDecoration: "none" }}>← Back to classrooms</Link>
      <span className="subject-pill" style={{ marginTop: 14 }}>New classroom</span>
      <h1 className="subject-title" style={{ fontSize: "clamp(30px, 4vw, 44px)", marginTop: 8 }}>
        SET UP THE <span className="accent">ROOM</span>
      </h1>

      <form className="t-card" style={{ marginTop: 16 }} onSubmit={handleSubmit} noValidate>
        {error ? (
          <div className="t-error" role="alert" style={{ padding: "10px 14px" }}>
            <p className="t-error-sub" style={{ margin: 0 }}>{error}</p>
          </div>
        ) : null}

        <div className="t-field">
          <label className="t-label" htmlFor="classroom-name">Classroom name *</label>
          <input
            id="classroom-name"
            className="t-input"
            placeholder="e.g. Class 9 — Rocket Science"
            value={name}
            onChange={(event) => setName(event.target.value)}
            required
          />
        </div>

        <div className="t-grid-2" style={{ gap: 12 }}>
          <div className="t-field" style={{ marginBottom: 0 }}>
            <label className="t-label" htmlFor="grade-level">Grade level *</label>
            <select id="grade-level" className="t-select" value={gradeLevel} onChange={(event) => setGradeLevel(event.target.value)}>
              {["6", "7", "8", "9", "10", "11", "12"].map((grade) => (
                <option key={grade} value={grade}>Grade {grade}</option>
              ))}
            </select>
          </div>
          <div className="t-field" style={{ marginBottom: 0 }}>
            <label className="t-label" htmlFor="academic-year">Academic year *</label>
            <input
              id="academic-year"
              className="t-input"
              placeholder="2026-27"
              value={academicYear}
              onChange={(event) => setAcademicYear(event.target.value)}
              required
            />
          </div>
        </div>

        <button type="submit" className="t-btn" disabled={busy} style={{ justifyContent: "center", marginTop: 6 }}>
          {busy ? "Creating…" : "Create classroom"}
        </button>
      </form>
    </div>
  );
}
