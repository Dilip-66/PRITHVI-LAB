"use client";

import dynamic from "next/dynamic";

const PhysicsLab = dynamic(() => import("@/components/PhysicsLab"), {
  ssr: false,
  loading: () => (
    <div
      style={{
        height: "100%",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        color: "rgba(22,22,22,0.65)",
      }}
    >
      Loading the physics lab…
    </div>
  ),
});

export default function PhysicsHero() {
  return <PhysicsLab />;
}
