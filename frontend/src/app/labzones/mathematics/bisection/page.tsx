import type { Metadata } from "next";
import BisectionLab from "@/components/math/BisectionLab";

export const metadata: Metadata = {
  title: "Bisection Method & Convergence — Mathematics Lab — PRITHVI LAB",
  description:
    "Find the root of x³ − x − 2 with a virtual bisection workbench: interval halving, Bolzano's theorem, method comparison, OLS regression of log₂ Δx and full convergence analysis.",
};

export default function BisectionPage() {
  return <BisectionLab />;
}
