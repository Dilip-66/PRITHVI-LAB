import type { Metadata } from "next";
import CalorimetryLab from "@/components/chemistry/CalorimetryLab";

export const metadata: Metadata = {
  title: "Enthalpy of Neutralization — Chemistry Lab — PRITHVI LAB",
  description:
    "Determine the molar enthalpy of acid-base neutralization with a virtual solution calorimeter: Dewar assembly, PTFE stirrer, thermistor readout, OLS regression from your own data.",
};

export default function CalorimetryPage() {
  return <CalorimetryLab />;
}
