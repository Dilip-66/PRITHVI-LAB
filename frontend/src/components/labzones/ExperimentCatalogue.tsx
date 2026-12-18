"use client";

import Link from "next/link";

export interface CatalogueItem {
  name: string;
  description: string;
  status: "live" | "soon";
  href?: string;
  level: string;
  icon: "pendulum" | "wave" | "magnet" | "flask" | "molecule" | "atom" | "orbit" | "graph" | "shapes" | "sigma" | "ruler" | "percent" | "battery" | "prism";
}

function Icon({ name }: { name: CatalogueItem["icon"] }) {
  const stroke = "currentColor";
  const common = {
    width: 24,
    height: 24,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke,
    strokeWidth: 1.8,
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const,
    "aria-hidden": true,
  };

  switch (name) {
    case "pendulum":
      return (
        <svg {...common}>
          <path d="M12 3v9" />
          <circle cx="12" cy="16" r="4" />
          <path d="M5 21h14" />
        </svg>
      );
    case "wave":
      return (
        <svg {...common}>
          <path d="M3 12c2-5 4-5 6 0s4 5 6 0 4-5 6 0" />
        </svg>
      );
    case "magnet":
      return (
        <svg {...common}>
          <path d="M6 4v7a6 6 0 0 0 12 0V4" />
          <path d="M6 4h4v6H6zM14 4h4v6h-4z" />
        </svg>
      );
    case "flask":
      return (
        <svg {...common}>
          <path d="M10 3h4M11 3v6l-5 8a3 3 0 0 0 2.6 4.5h6.8A3 3 0 0 0 18 17l-5-8V3" />
          <path d="M8.5 15h7" />
        </svg>
      );
    case "molecule":
      return (
        <svg {...common}>
          <circle cx="6" cy="12" r="2.4" />
          <circle cx="13" cy="6" r="2" />
          <circle cx="17.5" cy="15" r="2.4" />
          <path d="M8.2 10.8 11.2 7.8M8.4 13.4l6.8 1.2" />
        </svg>
      );
    case "atom":
      return (
        <svg {...common}>
          <circle cx="12" cy="12" r="1.6" />
          <ellipse cx="12" cy="12" rx="9" ry="3.6" />
          <ellipse cx="12" cy="12" rx="9" ry="3.6" transform="rotate(60 12 12)" />
          <ellipse cx="12" cy="12" rx="9" ry="3.6" transform="rotate(120 12 12)" />
        </svg>
      );
    case "orbit":
      return (
        <svg {...common}>
          <circle cx="12" cy="12" r="2" />
          <path d="M12 4c4.4 0 8 3.6 8 8s-3.6 8-8 8-8-3.6-8-8" />
          <path d="M20 4l-3 3" />
        </svg>
      );
    case "graph":
      return (
        <svg {...common}>
          <path d="M4 4v16h16" />
          <path d="M7 15l4-5 4 3 5-7" />
        </svg>
      );
    case "shapes":
      return (
        <svg {...common}>
          <rect x="3" y="13" width="7" height="7" />
          <circle cx="16.5" cy="16.5" r="3.5" />
          <path d="M9 7l3.5-4L16 7z" />
        </svg>
      );
    case "sigma":
      return (
        <svg {...common}>
          <path d="M6 5h12l-7 7 7 7H6" />
        </svg>
      );
    case "ruler":
      return (
        <svg {...common}>
          <rect x="3" y="9" width="18" height="6" />
          <path d="M7 9v3M11 9v3M15 9v3" />
        </svg>
      );
    case "percent":
      return (
        <svg {...common}>
          <path d="M19 5L5 19" />
          <circle cx="7.5" cy="7.5" r="2.2" />
          <circle cx="16.5" cy="16.5" r="2.2" />
        </svg>
      );
    case "battery":
      return (
        <svg {...common}>
          <rect x="2" y="8" width="17" height="8" rx="1.5" />
          <path d="M22 11v2M6 12h2M10 12h2" />
        </svg>
      );
    case "prism":
      return (
        <svg {...common}>
          <path d="M12 3l8 17H4z" />
          <path d="M12 3v17" />
        </svg>
      );
  }
}

export default function ExperimentCatalogue({ items }: { items: CatalogueItem[] }) {
  return (
    <div className="catalogue-grid">
      {items.map((item) => {
        const body = (
          <>
            <div className="exp-card-top">
              <span className="exp-icon">
                <Icon name={item.icon} />
              </span>
              <span
                className={`exp-badge ${item.status === "live" ? "exp-badge--live" : "exp-badge--soon"}`}
              >
                {item.status === "live" ? "Live" : "In development"}
              </span>
            </div>
            <h3 className="exp-name">{item.name}</h3>
            <p className="exp-desc">{item.description}</p>
            <div className="exp-foot">
              <span>{item.level}</span>
              {item.status === "live" ? (
                <span>Enter experiment →</span>
              ) : (
                <span style={{ color: "rgba(22,22,22,0.45)" }}>Coming soon</span>
              )}
            </div>
          </>
        );

        if (item.status === "live" && item.href) {
          return (
            <Link key={item.name} className="exp-card exp-card--live" href={item.href}>
              {body}
            </Link>
          );
        }

        return (
          <div
            key={item.name}
            className="exp-card exp-card--soon"
            aria-disabled="true"
          >
            {body}
          </div>
        );
      })}
    </div>
  );
}
