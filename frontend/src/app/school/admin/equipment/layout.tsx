import { Suspense, type ReactNode } from "react";
import { EquipmentShell } from "@/components/equipment/EquipmentSidebar";

export default function SchoolAdminEquipmentLayout({ children }: { children: ReactNode }) {
  return (
    <Suspense fallback={null}>
      <EquipmentShell portal="school">{children}</EquipmentShell>
    </Suspense>
  );
}
