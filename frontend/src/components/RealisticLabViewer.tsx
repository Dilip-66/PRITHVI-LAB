
"use client";

import { Suspense, useMemo } from "react";
import { Canvas } from "@react-three/fiber";
import { Html, OrbitControls, useGLTF } from "@react-three/drei";
import * as THREE from "three";

function LaboratoryModel() {
  const { scene } = useGLTF(
    "/models/cozy-science-lab/pendulum.glb"
  );

  const model = useMemo(() => {
    const clone = scene.clone(true);

    const bounds = new THREE.Box3().setFromObject(clone);
    const center = bounds.getCenter(new THREE.Vector3());

    clone.position.x -= center.x;
    clone.position.z -= center.z;
    clone.position.y -= bounds.min.y;

    return clone;
  }, [scene]);

  return <primitive object={model} />;
}

function Loading() {
  return (
    <Html center>
      <div className="rounded-xl bg-slate-950 px-5 py-3 text-white">
        Loading complete laboratory...
      </div>
    </Html>
  );
}

export default function RealisticLabViewer() {
  return (
    <div className="relative h-screen w-full overflow-hidden bg-[#9caeb8]">
      <div className="pointer-events-none absolute left-6 top-6 z-10 rounded-xl border border-white/20 bg-slate-950/80 px-5 py-4 text-white backdrop-blur">
        <p className="text-xs tracking-[0.2em] text-cyan-300">
          PRITHVI LAB
        </p>
        <h1 className="mt-1 text-xl font-bold">
          Research Laboratory
        </h1>
        <p className="mt-1 text-xs text-slate-300">
          Realistic 3D Environment
        </p>
      </div>

      <Canvas
        shadows
        dpr={[1, 1.5]}
        camera={{
          position: [15, 11, 18],
          fov: 45,
          near: 0.1,
          far: 100,
        }}
        gl={{ antialias: true, powerPreference: "high-performance" }}
      >
        <color attach="background" args={["#a9bbc4"]} />

        <ambientLight intensity={1.4} />

        <directionalLight
          position={[8, 15, 10]}
          intensity={2.2}
          castShadow
          shadow-mapSize={[2048, 2048]}
        />

        <directionalLight
          position={[-10, 8, -8]}
          intensity={0.8}
          color="#d5e8ff"
        />

        <Suspense fallback={<Loading />}>
          <LaboratoryModel />
        </Suspense>

        <OrbitControls
          makeDefault
          target={[0, 1, 0]}
          enableDamping
          dampingFactor={0.06}
          minDistance={4}
          maxDistance={35}
          maxPolarAngle={Math.PI / 2}
        />
      </Canvas>

      <div className="pointer-events-none absolute bottom-5 left-6 rounded-lg bg-slate-950/75 px-4 py-2 text-xs text-white">
        Drag to rotate · Scroll to zoom · Right-click to pan
      </div>
    </div>
  );
}

useGLTF.preload("/models/cozy-science-lab/pendulum.glb");
