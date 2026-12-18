import type { Metadata } from "next";
import LabZones from "@/components/labzones/LabZones";

export const metadata: Metadata = {
  title: "Lab Zones — PRITHVIX",
  description:
    "Choose your world: Physics, Chemistry or Mathematics. Immersive 3D labs with prediction-first experiments and honest evidence, built for classrooms.",
};

export default function LabPage() {
  return <LabZones />;
}
