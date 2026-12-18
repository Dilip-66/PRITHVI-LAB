"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Wordmark } from "@/components/landing/Header";
import { postLogout, setToken } from "@/lib/api";
import { signOutEverywhere } from "@/lib/auth";

const NAV = [
  { href: "/teacher/dashboard", label: "Overview", icon: "home" },
  { href: "/teacher/classrooms", label: "Classrooms", icon: "grid" },
  { href: "/teacher/experiments", label: "Experiments", icon: "flask" },
  { href: "/teacher/investigations", label: "Investigations", icon: "rocket" },
  { href: "/teacher/reviews", label: "Submissions", icon: "inbox" },
] as const;

function Icon({ name }: { name: string }) {
  const common = { width: 18, height: 18, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: 1.8, strokeLinecap: "round" as const, strokeLinejoin: "round" as const, "aria-hidden": true };
  switch (name) {
    case "home":
      return <svg {...common}><path d="M3 12.5 12 4l9 8.5" /><path d="M5.5 11v9h13v-9" /></svg>;
    case "grid":
      return <svg {...common}><rect x="3.5" y="3.5" width="7" height="7" rx="1.5" /><rect x="13.5" y="3.5" width="7" height="7" rx="1.5" /><rect x="3.5" y="13.5" width="7" height="7" rx="1.5" /><rect x="13.5" y="13.5" width="7" height="7" rx="1.5" /></svg>;
    case "flask":
      return <svg {...common}><path d="M9.5 3h5" /><path d="M10 3v6.3L4.8 17a2.3 2.3 0 0 0 2.1 3h10.2a2.3 2.3 0 0 0 2.1-3L14 9.3V3" /><path d="M7.5 14h9" /></svg>;
    case "rocket":
      return <svg {...common}><path d="M12 15.5c-2-1-3-3-3.5-6 1.5-4 4.5-6.5 9-7-.5 4.5-3 7.5-6 9" /><path d="M8 13c-2 .5-3.5 2-4 5 3-.5 4.5-2 5-4" /><path d="M13 11l-3-3" /><circle cx="13.5" cy="8.5" r="1.2" /></svg>;
    case "inbox":
      return <svg {...common}><path d="M4 13l2.5-7h11L20 13v6a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 19z" /><path d="M4 13h5l1.5 2.5h3L15 13h5" /></svg>;
    default:
      return null;
  }
}

export function TeacherSidebar({ teacherName }: { teacherName: string }) {
  const pathname = usePathname();
  const router = useRouter();

  const initials = teacherName
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("");

  const handleLogout = async () => {
    try {
      await postLogout();
    } catch {
      // The backend is unreachable; still end the local session.
    }
    await signOutEverywhere();
    setToken("");
    router.replace("/login");
  };

  return (
    <aside className="t-sidebar" aria-label="Teacher navigation">
      <Link className="t-side-brand" href="/" aria-label="PRITHVIX home">
        <Wordmark />
        <span className="t-side-kicker">Teacher</span>
      </Link>

      <div>
        <div className="t-side-label">Workspace</div>
        <nav className="t-side-nav">
          {NAV.map((item) => {
            const active =
              pathname === item.href || pathname.startsWith(`${item.href}/`);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`t-side-link${active ? " t-side-link--active" : ""}`}
                aria-current={active ? "page" : undefined}
              >
                <Icon name={item.icon} />
                {item.label}
              </Link>
            );
          })}
        </nav>
      </div>

      <div className="t-side-foot">
        <div className="t-side-teacher">
          <span className="t-avatar" aria-hidden="true">{initials || "T"}</span>
          <span>
            <span className="t-side-teacher-name">{teacherName}</span>
            <br />
            <span className="t-side-teacher-role">Science Teacher</span>
          </span>
        </div>
        <button type="button" className="t-side-logout" onClick={handleLogout}>
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
            <path d="m16 17 5-5-5-5" />
            <path d="M21 12H9" />
          </svg>
          Sign out
        </button>
      </div>
    </aside>
  );
}
