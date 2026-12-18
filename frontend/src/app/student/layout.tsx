import { Suspense, type ReactNode } from "react";
import { StudentLayoutClient } from "@/components/student/StudentLayoutClient";

// Student pages are client-rendered against the student pass in the browser;
// there is no static shell to validate for instant navigation.
export const instant = false;

export default function StudentLayout({ children }: { children: ReactNode }) {
  return (
    <Suspense fallback={null}>
      <StudentLayoutClient>{children}</StudentLayoutClient>
    </Suspense>
  );
}
