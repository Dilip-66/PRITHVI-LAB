"use client";

import { useEffect, useState, type ReactNode } from "react";
import { usePathname, useRouter } from "next/navigation";
import Link from "next/link";
import { Wordmark } from "@/components/landing/Header";
import { getGroupToken, getStudentToken, setGroupToken, setStudentToken } from "@/lib/api";
import { signOutStudent } from "@/lib/auth";
import { studentMe } from "@/lib/student/student-api";
import type { StudentContext } from "@/lib/student/student-types";

export function StudentSidebar() {
  const pathname = usePathname();
  const router = useRouter();
  const [ctx, setCtx] = useState<StudentContext | null>(null);

  useEffect(() => {
    if (!getGroupToken() && !getStudentToken()) {
      setCtx(null);
      return;
    }
    studentMe()
      .then(setCtx)
      .catch(() => setCtx(null));
  }, [pathname]);

  const leave = () => {
    setGroupToken("");
    setStudentToken("");
    void signOutStudent();
    router.replace("/student/login");
  };

  const links = [
    { href: "/student/dashboard", label: "Home", icon: "home" },
    { href: "/student/experiments", label: "Experiments", icon: "flask" },
    { href: "/student/assignments", label: "Assignments", icon: "clipboard" },
    { href: "/student/progress", label: "Progress", icon: "chart" },
    { href: "/student/resources", label: "Resources", icon: "book" },
    { href: "/student/settings", label: "Settings", icon: "gear" },
  ];

  const isAccount = ctx?.kind === "account";
  const display = isAccount ? (ctx?.display_name ?? "Student") : (ctx?.group_name ?? "Student");
  const subline = isAccount
    ? (ctx?.joined_classrooms
        ? `${ctx.joined_classrooms} classroom${ctx.joined_classrooms === 1 ? "" : "s"}`
        : "No classroom yet")
    : (ctx?.classroom_name ?? "Classroom");
  const initials = display
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("");

  return (
    <aside className="t-sidebar" aria-label="Student navigation">
      <Link className="t-side-brand" href="/" aria-label="PRITHVIX home">
        <Wordmark />
        <span className="t-side-kicker">Student</span>
      </Link>

      <div>
        <div className="t-side-label">Learning</div>
        <nav className="t-side-nav">
          {links.map((item) => {
            const active = pathname === item.href || (item.href !== "/student/dashboard" && pathname.startsWith(item.href));
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`t-side-link${active ? " t-side-link--active" : ""}`}
                aria-current={active ? "page" : undefined}
              >
                <SideIcon name={item.icon} />
                {item.label}
              </Link>
            );
          })}
        </nav>
      </div>

      <div className="t-side-foot">
        <div className="t-side-teacher">
          <span className="t-avatar" aria-hidden="true">{initials || "S"}</span>
          <span>
            <span className="t-side-teacher-name">{display}</span>
            <br />
            <span className="t-side-teacher-role">{subline}</span>
          </span>
        </div>
        <button type="button" className="t-side-logout" onClick={leave}>
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
            <path d="m16 17 5-5-5-5" />
            <path d="M21 12H9" />
          </svg>
          {isAccount ? "Sign out" : "Leave session"}
        </button>
      </div>
    </aside>
  );
}

function SideIcon({ name }: { name: string }) {
  const common = { width: 18, height: 18, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: 1.8, strokeLinecap: "round" as const, strokeLinejoin: "round" as const, "aria-hidden": true };
  switch (name) {
    case "home":
      return <svg {...common}><path d="M3 12.5 12 4l9 8.5" /><path d="M5.5 11v9h13v-9" /></svg>;
    case "flask":
      return <svg {...common}><path d="M9.5 3h5" /><path d="M10 3v6.3L4.8 17a2.3 2.3 0 0 0 2.1 3h10.2a2.3 2.3 0 0 0 2.1-3L14 9.3V3" /><path d="M7.5 14h9" /></svg>;
    case "clipboard":
      return <svg {...common}><rect x="5" y="4" width="14" height="17" rx="2" /><path d="M9 4a2 2 0 0 1 6 0" /><path d="M9 11h6M9 15h6" /></svg>;
    case "chart":
      return <svg {...common}><path d="M4 19 4 4M4 19h16" /><path d="M8 15l4-5 4 3 4-6" /></svg>;
    case "book":
      return <svg {...common}><path d="M4 5a2 2 0 0 1 2-2h12v16H6a2 2 0 0 0-2 2z" /><path d="M6 19h12" /></svg>;
    case "gear":
      return <svg {...common}><circle cx="12" cy="12" r="3.2" /><path d="M19.5 12a7.6 7.6 0 0 0-.3-1.9l2-1.4-2-3.4-2.4.9a7.5 7.5 0 0 0-1.7-1l-.3-2.4h-4l-.3 2.4a7.5 7.5 0 0 0-1.7 1l-2.4-.9-2 3.4 2 1.4a7.6 7.6 0 0 0-.3 1.9 7.6 7.6 0 0 0 .3 1.9l-2 1.4 2 3.4 2.4-.9a7.5 7.5 0 0 0 1.7 1l.3 2.4h4l.3-2.4a7.5 7.5 0 0 0 1.7-1l2.4.9 2-3.4-2-1.4c.2-.6.3-1.2.3-1.9Z" /></svg>;
    default:
      return null;
  }
}

export default function StudentShell({ children }: { children: ReactNode }) {
  return (
    <div className="t-shell">
      <StudentSidebar />
      <div className="t-main">{children}</div>
    </div>
  );
}
