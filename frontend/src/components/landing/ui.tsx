import type { ReactNode } from "react";
import { WAITLIST_URL } from "@/lib/assets";

export function Seal({ label = "P", className = "" }: { label?: string; className?: string }) {
  return (
    <span className={`seal ${className}`} aria-hidden="true">
      <span>{label}</span>
    </span>
  );
}

export function WaitlistButton({
  children = "JOIN WAITLIST",
  className = "",
  seal = true,
  href = WAITLIST_URL,
}: {
  children?: ReactNode;
  className?: string;
  seal?: boolean;
  href?: string;
}) {
  return (
    <a className={`btn-lime ${className}`} href={href}>
      <span className="btn-lime-label">{children}</span>
      {seal ? <Seal /> : null}
    </a>
  );
}

export function Kicker({
  children,
  variant = "strip",
  className = "",
  rotate,
}: {
  children: ReactNode;
  variant?: "strip" | "blob";
  className?: string;
  rotate?: string;
}) {
  return (
    <span
      className={`kicker kicker-${variant} ${className}`}
      style={rotate ? { transform: `rotate(${rotate})` } : undefined}
    >
      {children}
    </span>
  );
}

export function Spark({ className = "" }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M12 2.5c.6 4.3 2.9 6.7 7.2 7.3-4.3.6-6.6 3-7.2 7.3-.6-4.3-2.9-6.7-7.2-7.3 4.3-.6 6.6-3 7.2-7.3Z"
        fill="currentColor"
        stroke="#161616"
        strokeWidth="1.6"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function FlowerIcon({ className = "" }: { className?: string }) {
  return (
    <span className={`flower-icon ${className}`} aria-hidden="true">
      <svg viewBox="0 0 24 24" fill="none">
        <path d="M12 5v14M5 12h14" stroke="#161616" strokeWidth="1.8" strokeLinecap="round" />
      </svg>
    </span>
  );
}

export function Scallop({
  position = "top",
  color = "cream",
  className = "",
}: {
  position?: "top" | "bottom";
  color?: "cream" | "maroon" | "lime";
  className?: string;
}) {
  return <span className={`scallop scallop-${position} scallop-${color} ${className}`} aria-hidden="true" />;
}

export function ArrowDoodle({ className = "" }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 76 66" fill="none" aria-hidden="true">
      <path
        d="M6 30c14-18 38-20 52-8 8 7 9 18 2 25-8 8-23 6-25-5-2-9 8-15 18-13 10 2 15 11 11 20"
        stroke="#161616"
        strokeWidth="3"
        strokeLinecap="round"
      />
      <path d="M3 44 7 30l13 5" stroke="#161616" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}
