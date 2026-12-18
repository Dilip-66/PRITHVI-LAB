import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "PRITHVI LAB — Virtual Pendulum Experiment",
  description:
    "Run a simple pendulum experiment: theory, large-angle simulation and stopwatch statistics computed by the PRITHVI LAB scientific engine.",
};

export default function LabLayout({ children }: { children: React.ReactNode }) {
  return children;
}
