import type { Metadata } from "next";
import PendulumLab from "@/components/pendulum/PendulumLab";

export const metadata: Metadata = {
  title: "Simple Pendulum Laboratory — Physics Lab — PRITHVI LAB",
  description:
    "Determine gravitational acceleration from the gradient of a graph of period squared against pendulum length. Virtual workbench, guided method, live laboratory notebook with least-squares fit, quiz and CSV export.",
};

export default function PendulumPage() {
  return <PendulumLab />;
}
