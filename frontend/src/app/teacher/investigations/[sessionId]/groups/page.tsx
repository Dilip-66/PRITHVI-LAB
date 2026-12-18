"use client";

import { use } from "react";
import Link from "next/link";
import { GroupManager } from "@/components/teacher/GroupManager";

export default function SessionGroupsPage({ params }: { params: Promise<{ sessionId: string }> }) {
  const { sessionId } = use(params);

  return (
    <div className="t-content">
      <Link href={`/teacher/investigations/${sessionId}`} className="t-help" style={{ textDecoration: "none" }}>← Back to the investigation</Link>
      <span className="subject-pill" style={{ marginTop: 14 }}>Groups for this session</span>
      <h1 className="subject-title" style={{ fontSize: "clamp(28px, 3.6vw, 42px)", marginTop: 8 }}>
        GROUPS &amp; <span className="accent">ROLES</span>
      </h1>
      <p className="t-help" style={{ marginTop: 8 }}>
        Add students, distribute the class automatically, and assign or rotate
        Experimenter, Recorder, Observer and Explainer roles.
      </p>
      <div style={{ marginTop: 16 }}>
        <GroupManager sessionId={sessionId} />
      </div>
    </div>
  );
}
