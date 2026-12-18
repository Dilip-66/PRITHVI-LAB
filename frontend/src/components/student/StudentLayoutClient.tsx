"use client";

import { useEffect, type ReactNode } from "react";
import { usePathname, useRouter } from "next/navigation";
import { getGroupToken, getStudentToken } from "@/lib/api";
import { StudentSidebar } from "@/components/student/StudentSidebar";

const STANDALONE_PATHS = new Set([
  "/student/join",
  "/student/join-classroom",
  "/student/login",
  "/student/signup",
]);

export function StudentLayoutClient({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const standalone = STANDALONE_PATHS.has(pathname);

  useEffect(() => {
    if (!standalone && !getGroupToken() && !getStudentToken()) {
      router.replace("/student/login");
    }
  }, [standalone, router]);

  if (standalone) {
    return <div className="subject-page" style={{ minHeight: "100vh" }}>{children}</div>;
  }

  return (
    <div className="t-shell">
      <StudentSidebar />
      <div className="t-main">{children}</div>
    </div>
  );
}
