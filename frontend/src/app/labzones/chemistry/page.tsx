import type { Metadata } from "next";
import ChemistryPageContent from "./ChemistryPageContent";

export const metadata: Metadata = {
  title: "Chemistry Lab — PRITHVIX",
  description:
    "Walk into the PRITHVIX chemistry lab: atoms, molecules, reactions and the science of matter — prediction-first experiments with immutable evidence.",
};

export default function ChemistryPage() {
  return <ChemistryPageContent />;
}
