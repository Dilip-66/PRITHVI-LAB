"use client";

import dynamic from "next/dynamic";
import { useEffect } from "react";

const RealisticLabViewer = dynamic(
  () => import("@/components/RealisticLabViewer"),
  {
    ssr: false,
    loading: () => (
      <div className="lab-overlay-loading">
        <span>Loading 3D lab…</span>
      </div>
    ),
  },
);

export function LabOverlay({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}) {
  useEffect(() => {
    if (!open) return;

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };

    document.addEventListener("keydown", onKeyDown);
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    return () => {
      document.removeEventListener("keydown", onKeyDown);
      document.body.style.overflow = previousOverflow;
    };
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="lab-overlay"
      role="dialog"
      aria-modal="true"
      aria-label="3D virtual laboratory"
    >
      <div className="lab-overlay-stage">
        <RealisticLabViewer />
      </div>
      <button
        type="button"
        className="lab-overlay-close"
        onClick={onClose}
        aria-label="Close 3D lab"
      >
        CLOSE ✕
      </button>
    </div>
  );
}
