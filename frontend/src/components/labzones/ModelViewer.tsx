"use client";

import { Suspense, useMemo } from "react";
import { Canvas } from "@react-three/fiber";
import { Bounds, Center, Html, OrbitControls, useGLTF } from "@react-three/drei";
import * as THREE from "three";

const MODEL_PATH = "/models/cozy-science-lab/";

function Model({ file }: { file: string }) {
  const { scene } = useGLTF(`${MODEL_PATH}${file}`);
  const model = useMemo(() => {
    const clone = scene.clone(true);
    const box = new THREE.Box3().setFromObject(clone);
    const size = box.getSize(new THREE.Vector3());
    const maxDimension = Math.max(size.x, size.y, size.z) || 1;
    clone.scale.setScalar(1.6 / maxDimension);
    return clone;
  }, [scene]);

  return (
    <Bounds fit clip observe margin={1.1}>
      <Center>
        <primitive object={model} />
      </Center>
    </Bounds>
  );
}

function Loading() {
  return (
    <Html center>
      <div style={{ color: "rgba(22,22,22,0.85)", fontSize: 12, whiteSpace: "nowrap" }}>
        Loading…
      </div>
    </Html>
  );
}

export default function ModelViewer({
  file,
  autoRotate = true,
  height = 300,
}: {
  file: string;
  autoRotate?: boolean;
  height?: number;
}) {
  return (
    <div style={{ width: "100%", height }} aria-hidden="true">
      <Canvas
        dpr={[1, 1.5]}
        camera={{ position: [2.2, 1.4, 2.6], fov: 42 }}
        gl={{ antialias: true, alpha: true }}
        style={{ background: "transparent" }}
      >
        <ambientLight intensity={1.35} />
        <directionalLight position={[5, 7, 4]} intensity={1.9} />
        <directionalLight position={[-4, 2, -4]} intensity={0.7} color="#ffd9a0" />
        <Suspense fallback={<Loading />}>
          <Model file={file} />
        </Suspense>
        <OrbitControls
          enableZoom={false}
          enablePan={false}
          autoRotate={autoRotate}
          autoRotateSpeed={1.4}
          enableDamping
          dampingFactor={0.06}
        />
      </Canvas>
    </div>
  );
}
