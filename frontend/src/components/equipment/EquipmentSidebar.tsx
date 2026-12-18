"use client";

import { Suspense, type ReactNode } from "react";
import Link from "next/link";
import { useEffect } from "react";
import { usePathname, useRouter } from "next/navigation";
import { Wordmark } from "@/components/landing/Header";
import { getToken, postLogout, setToken } from "@/lib/api";
import { signOutEverywhere } from "@/lib/auth";

export type EquipmentPortal = "school" | "hub";

const SCHOOL_NAV = [
  { href: "/school/equipment", label: "Overview", icon: "home" },
  { href: "/school/equipment/catalogue", label: "Browse kits", icon: "flask" },
  { href: "/school/equipment/bookings", label: "My bookings", icon: "clipboard" },
  { href: "/school/admin/equipment", label: "Admin", icon: "gear" },
] as const;

const HUB_NAV = [
  { href: "/hub", label: "Overview", icon: "home" },
  { href: "/hub/requests", label: "Booking requests", icon: "inbox" },
  { href: "/hub/inventory", label: "Inventory", icon: "grid" },
  { href: "/hub/exceptions", label: "Exceptions", icon: "alert" },
] as const;

function Icon({ name }: { name: string }) {
  const common = { width: 18, height: 18, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: 1.8, strokeLinecap: "round" as const, strokeLinejoin: "round" as const, "aria-hidden": true };
  switch (name) {
    case "home":
      return <svg {...common}><path d="M3 12.5 12 4l9 8.5" /><path d="M5.5 11v9h13v-9" /></svg>;
    case "flask":
      return <svg {...common}><path d="M9.5 3h5" /><path d="M10 3v6.3L4.8 17a2.3 2.3 0 0 0 2.1 3h10.2a2.3 2.3 0 0 0 2.1-3L14 9.3V3" /><path d="M7.5 14h9" /></svg>;
    case "clipboard":
      return <svg {...common}><rect x="5" y="4" width="14" height="17" rx="2" /><path d="M9 4a2 2 0 0 1 6 0" /><path d="M9 11h6M9 15h6" /></svg>;
    case "gear":
      return <svg {...common}><circle cx="12" cy="12" r="3.2" /><path d="M19.5 12a7.6 7.6 0 0 0-.3-1.9l2-1.4-2-3.4-2.4.9a7.5 7.5 0 0 0-1.7-1l-.3-2.4h-4l-.3 2.4a7.5 7.5 0 0 0-1.7 1l-2.4-.9-2 3.4 2 1.4a7.6 7.6 0 0 0-.3 1.9 7.6 7.6 0 0 0 .3 1.9l-2 1.4 2 3.4 2.4-.9a7.5 7.5 0 0 0 1.7 1l.3 2.4h4l.3-2.4a7.5 7.5 0 0 0 1.7-1l2.4.9 2-3.4-2-1.4c.2-.6.3-1.2.3-1.9Z" /></svg>;
    case "inbox":
      return <svg {...common}><path d="M4 13l2.5-7h11L20 13v6a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 19z" /><path d="M4 13h5l1.5 2.5h3L15 13h5" /></svg>;
    case "grid":
      return <svg {...common}><rect x="3.5" y="3.5" width="7" height="7" rx="1.5" /><rect x="13.5" y="3.5" width="7" height="7" rx="1.5" /><rect x="3.5" y="13.5" width="7" height="7" rx="1.5" /><rect x="13.5" y="13.5" width="7" height="7" rx="1.5" /></svg>;
    case "alert":
      return <svg {...common}><path d="M12 4 2.5 20h19L12 4Z" /><path d="M12 10v4M12 17h.01" /></svg>;
    default:
      return null;
  }
}

export function EquipmentShell({ portal, children }: { portal: EquipmentPortal; children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
    }
  }, [router]);

  const links = portal === "school" ? SCHOOL_NAV : HUB_NAV;
  const kicker = portal === "school" ? "Equipment" : "Hub Ops";
  const signOutLabel = "Sign out";

  const signOut = async () => {
    try {
      await postLogout();
    } catch {
      // Backend unreachable — end the local session anyway.
    }
    await signOutEverywhere();
    setToken("");
    router.replace("/login");
  };

  return (
    <div className="t-shell">
      <Suspense fallback={null}>
        <aside className="t-sidebar" aria-label={portal === "school" ? "Equipment navigation" : "Hub operations navigation"}>
        <Link className="t-side-brand" href="/" aria-label="PRITHVIX home">
          <Wordmark />
          <span className="t-side-kicker">{kicker}</span>
        </Link>

        <div>
          <div className="t-side-label">{portal === "school" ? "School" : "Hub"}</div>
          <nav className="t-side-nav">
            {links.map((item) => {
              const active = portal === "school" && item.href === "/school/equipment"
                ? pathname === item.href
                : pathname === item.href || pathname.startsWith(item.href + "/");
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
            <span className="t-avatar" aria-hidden="true">{portal === "school" ? "SC" : "HB"}</span>
            <span>
              <span className="t-side-teacher-name">{portal === "school" ? "School workspace" : "Hub control"}</span>
              <br />
              <span className="t-side-teacher-role">{portal === "school" ? "Demo STEM Senior School" : "Bengaluru Hub A"}</span>
            </span>
          </div>
          <button type="button" className="t-side-logout" onClick={signOut}>
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
              <path d="m16 17 5-5-5-5" />
              <path d="M21 12H9" />
            </svg>
            {signOutLabel}
          </button>
        </div>
        </aside>
      </Suspense>
      <div className="t-main">{children}</div>
    </div>
  );
}
