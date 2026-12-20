"use client";

import { Suspense, useMemo } from "react";
import { Canvas } from "@react-three/fiber";
import { Html, OrbitControls, useGLTF } from "@react-three/drei";
import * as THREE from "three";

type LabCanvasProps = {
  children: React.ReactNode;
  backgroundColor: string;
  fogColor: string;
  cameraPosition: [number, number, number];
  ambientIntensity?: number;
};

export function LabCanvas({
  children,
  backgroundColor,
  fogColor,
  cameraPosition,
  ambientIntensity = 1.5,
}: LabCanvasProps) {
  return (
    <Canvas
      shadows
      dpr={[1, 1.5]}
      camera={{
        position: cameraPosition,
        fov: 48,
        near: 0.1,
        far: 100,
      }}
    >
      <color attach="background" args={[backgroundColor]} />
      <fog attach="fog" args={[fogColor, 17, 32]} />

      <ambientLight intensity={ambientIntensity} />

      <directionalLight
        position={[-5, 9, 6]}
        intensity={2.1}
        castShadow
        shadow-mapSize-width={1024}
        shadow-mapSize-height={1024}
      />

      <directionalLight
        position={[5, 7, -4]}
        intensity={1.0}
        color="#d5eaff"
      />

      <Suspense
        fallback={
          <Html center>
            <div className="rounded-lg bg-[#161616] px-5 py-3 text-[#f7f6f0]">
              Loading laboratory equipment…
            </div>
          </Html>
        }
      >
        {children}
      </Suspense>

      <OrbitControls
        makeDefault
        target={[0, 1.1, -0.5]}
        enableDamping
        dampingFactor={0.06}
        minDistance={4}
        maxDistance={24}
        maxPolarAngle={Math.PI / 2.05}
      />
    </Canvas>
  );
}

const MODEL_PATH = "/models/cozy-science-lab/";

type AssetProps = {
  file: string;
  position: [number, number, number];
  fit: number;
  rotation?: [number, number, number];
};

export function Asset({
  file,
  position,
  fit,
  rotation = [0, 0, 0],
}: AssetProps) {
  const { scene } = useGLTF(`${MODEL_PATH}${file}`);

  const model = useMemo(() => {
    const clone = scene.clone(true);
    const bounds = new THREE.Box3().setFromObject(clone);
    const size = bounds.getSize(new THREE.Vector3());
    const center = bounds.getCenter(new THREE.Vector3());

    const maxDimension = Math.max(size.x, size.y, size.z);
    const scale = fit / (maxDimension || 1);

    clone.scale.setScalar(scale);
    clone.position.set(
      -center.x * scale,
      -bounds.min.y * scale,
      -center.z * scale
    );

    return clone;
  }, [scene, fit]);

  return (
    <primitive
      object={model}
      position={position}
      rotation={rotation}
    />
  );
}
