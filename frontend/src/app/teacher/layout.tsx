"use client";

import { Suspense, useEffect, useState, type ReactNode } from "react";
import { usePathname, useRouter } from "next/navigation";
import Link from "next/link";
import { TeacherSidebar } from "@/components/layout/TeacherSidebar";
import { getAuthMe, getToken, setToken, ApiError } from "@/lib/api";
import { getPersistedTeacherAccessToken, getSupabase } from "@/lib/auth";

export default function TeacherLayout({ children }: { children: ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const [teacherName, setTeacherName] = useState<string | null>(null);
  const [failed, setFailed] = useState<string | null>(null);

  useEffect(() => {
    // Browser storage is origin-scoped. Keep local development on the
    // canonical localhost origin so a session created at localhost is not
    // mistaken for an unauthenticated session at 127.0.0.1.
    if (
      window.location.hostname === "127.0.0.1" &&
      window.location.port
    ) {
      const canonical = new URL(window.location.href);
      canonical.hostname = "localhost";
      window.location.replace(canonical.toString());
      return;
    }

    if (pathname === "/teacher/signup") {
      return;
    }

    let cancelled = false;
    const authenticate = async () => {
      let token = getToken();

      // Supabase persists the authenticated session across tabs, while the
      // API bearer token is intentionally scoped to the current tab. Restore
      // the token from the existing Supabase session before treating the user
      // as logged out.
      if (!token) {
        const persistedToken = getPersistedTeacherAccessToken();
        if (persistedToken) {
          setToken(persistedToken);
          token = persistedToken;
        }
      }

      if (!token) {
        try {
          const supabase = getSupabase();
          const session = (await supabase?.auth.getSession())?.data.session;
          if (session?.access_token) {
            setToken(session.access_token);
            token = session.access_token;
          }
        } catch {
          token = "";
        }
      }

      if (cancelled) return;
      if (!token) {
        router.replace("/login");
        return;
      }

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
    };

    void authenticate();

    return () => {
      cancelled = true;
    };
  }, [pathname, router]);

  if (pathname === "/teacher/signup") {
    return <>{children}</>;
  }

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

  if (teacherName === null) {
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
