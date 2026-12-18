import { Suspense, type ReactNode } from "react";
import { EquipmentShell } from "@/components/equipment/EquipmentSidebar";

export default function HubLayout({ children }: { children: ReactNode }) {
  return (
    <Suspense fallback={null}>
      <EquipmentShell portal="hub">{children}</EquipmentShell>
    </Suspense>
  );
}
