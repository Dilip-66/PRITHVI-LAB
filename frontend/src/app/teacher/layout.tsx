"use client";

import { Suspense, useEffect, useState, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { TeacherSidebar } from "@/components/layout/TeacherSidebar";
import { getAuthMe, getToken, ApiError } from "@/lib/api";

export default function TeacherLayout({ children }: { children: ReactNode }) {
  const router = useRouter();
  const [teacherName, setTeacherName] = useState<string | null>(null);
  const [failed, setFailed] = useState<string | null>(null);

  useEffect(() => {
    const token = getToken();
    if (!token) {
      router.replace("/login");
      return;
    }

    let cancelled = false;
    getAuthMe()
      .then((me) => {
        if (cancelled) return;
        if (me.actor_type !== "teacher") {
          setFailed("This account is not a teacher account.");
          return;
        }
        setTeacherName(me.display_name);
      })
      .catch((error) => {
        if (cancelled) return;
        if (error instanceof ApiError && error.status === 0) {
          setFailed("Cannot reach the backend. Check that the API is running and try again.");
          return;
        }
        // Token rejected or expired: clear it and send the teacher to login.
        // Unsynced workspace records live in IndexedDB and survive this.
        router.replace("/login");
      });

    return () => {
      cancelled = true;
    };
  }, [router]);

  if (failed) {
    return (
      <main className="subject-page" style={{ display: "grid", placeItems: "center", minHeight: "100vh" }}>
        <div className="t-empty" style={{ maxWidth: 460 }}>
          <div className="t-empty-title">Teacher access needed</div>
          <p className="t-empty-sub" style={{ margin: 0 }}>{failed}</p>
          <Link className="t-btn" href="/login">Go to sign in</Link>
        </div>
      </main>
    );
  }

  if (!teacherName) {
    return (
      <main className="subject-page" style={{ display: "grid", placeItems: "center", minHeight: "100vh" }}>
        <div className="t-loading" role="status" aria-live="polite">
          <div className="t-spinner" aria-hidden="true" />
          <p className="t-empty-sub" style={{ margin: 0 }}>Checking your teacher credentials…</p>
        </div>
      </main>
    );
  }

  return (
    <div className="t-shell">
      <Suspense fallback={<aside className="t-sidebar" />}>
        <TeacherSidebar teacherName={teacherName} />
      </Suspense>
      <div className="t-main">{children}</div>
    </div>
  );
}
