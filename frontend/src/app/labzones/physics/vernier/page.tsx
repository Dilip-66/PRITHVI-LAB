import type { Metadata } from "next";
import VernierLab from "@/components/vernier/VernierLab";

export const metadata: Metadata = {
  title: "Vernier & Micrometer Metrology — Physics Lab — PRITHVI LAB",
  description:
    "Determine π from C = πd with a virtual precision workbench: vernier calipers, micrometer gauge, zero-error explorer, guided method, live regression notebook, quiz and CSV export.",
};

export default function VernierPage() {
  return <VernierLab />;
}
