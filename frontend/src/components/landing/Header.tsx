"use client";

import { useEffect, useState } from "react";
import { WAITLIST_URL } from "@/lib/assets";
import { LabOverlay } from "@/components/LabOverlay";
import { Seal } from "./ui";

const LINKS = [
  { label: "The Lab", href: "/labzones" },
  { label: "What's built", href: "#built" },
  { label: "Pricing", href: "#pricing" },
  { label: "For schools", href: "#partnership" },
  { label: "Equipment network", href: "#equipment" },
  { label: "FAQ", href: "#faq" },
];

function Wordmark({ className = "" }: { className?: string }) {
  return (
    <span className={`wordmark ${className}`} aria-label="PRITHVIX">
      <span>PRIT</span>
      <span className="wordmark-k">H</span>
      <span>VIX</span>
    </span>
  );
}

export function Header() {
  const [open, setOpen] = useState(false);
  const [labOpen, setLabOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 24);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    document.body.style.overflow = open ? "hidden" : "";
    return () => {
      document.body.style.overflow = "";
    };
  }, [open]);

  return (
    <>
      <header className={`site-header ${scrolled ? "is-scrolled" : ""}`}>
        <div className="site-header-inner">
          <a className="logo" href="#top" aria-label="PRITHVIX home">
            <Wordmark />
          </a>

          <div className="nav-shell">
            <nav className="nav-links" aria-label="Main navigation">
              {LINKS.map((link) => (
                <a key={link.href} href={link.href} className="nav-link">
                  {link.label}
                </a>
              ))}
              <a href="/teacher" className="nav-link">Teachers</a>
              <a href="/student/signup" className="nav-link">Students</a>
            </nav>
            <button
              type="button"
              className="nav-link nav-lab"
              onClick={() => setLabOpen(true)}
            >
              <span className="nav-lab-dot" aria-hidden="true" />
              3D LAB
            </button>
            <a className="btn-lime nav-cta" href={WAITLIST_URL}>
              <span className="btn-lime-label">JOIN WAITLIST</span>
              <Seal />
            </a>
          </div>

          <button
            type="button"
            className={`nav-burger ${open ? "is-open" : ""}`}
            aria-label={open ? "Close menu" : "Open menu"}
            aria-expanded={open}
            onClick={() => setOpen((value) => !value)}
          >
            <span />
            <span />
            <span />
          </button>
        </div>
      </header>

      <div className={`mobile-menu ${open ? "is-open" : ""}`}>
        <nav aria-label="Mobile navigation">
          {LINKS.map((link) => (
            <a key={link.href} href={link.href} onClick={() => setOpen(false)}>
              {link.label}
            </a>
          ))}
          <button
            type="button"
            className="mobile-lab"
            onClick={() => {
              setOpen(false);
              setLabOpen(true);
            }}
          >
            <span className="nav-lab-dot" aria-hidden="true" />
            OPEN 3D LAB
          </button>
          <a href="/teacher" onClick={() => setOpen(false)}>Teachers portal</a>
          <a href="/student/signup" onClick={() => setOpen(false)}>Students portal</a>
          <a className="btn-lime" href={WAITLIST_URL} onClick={() => setOpen(false)}>
            <span className="btn-lime-label">JOIN WAITLIST</span>
            <Seal />
          </a>
        </nav>
      </div>

      <LabOverlay open={labOpen} onClose={() => setLabOpen(false)} />
    </>
  );
}

export { Wordmark };
