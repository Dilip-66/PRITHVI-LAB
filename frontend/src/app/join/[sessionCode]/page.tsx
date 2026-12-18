"use client";

import { Suspense } from "react";
import { useParams } from "next/navigation";
import { JoinFlow } from "@/components/student/JoinFlow";

function JoinWithCode() {
  const params = useParams<{ sessionCode: string }>();
  const initialCode = decodeURIComponent(params.sessionCode ?? "").toUpperCase();
  return <JoinFlow initialCode={initialCode} />;
}

export default function JoinWithCodePage() {
  return (
    <Suspense fallback={null}>
      <JoinWithCode />
    </Suspense>
  );
}
