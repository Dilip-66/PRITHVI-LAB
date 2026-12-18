"use client";

import dynamic from "next/dynamic";

const ModelViewer = dynamic(() => import("./ModelViewer"), {
  ssr: false,
  loading: () => <div style={{ height: 240 }} aria-hidden="true" />,
});

export default function ClientModelViewer({
  file,
  height = 260,
  autoRotate = true,
}: {
  file: string;
  height?: number;
  autoRotate?: boolean;
}) {
  return <ModelViewer file={file} height={height} autoRotate={autoRotate} />;
}
