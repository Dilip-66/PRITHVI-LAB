"use client";

import { Suspense, useEffect, useMemo, useRef } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { Bounds, Center, Html, OrbitControls, useGLTF } from "@react-three/drei";
import * as THREE from "three";

function PendulumModel() {
  const { scene } = useGLTF("/models/cozy-science-lab/pendulum.glb");
  const model = useMemo(() => {
    const clone = scene.clone(true);
    const bounds = new THREE.Box3().setFromObject(clone);
    const size = bounds.getSize(new THREE.Vector3());
    const center = bounds.getCenter(new THREE.Vector3());
    const maxDimension = Math.max(size.x, size.y, size.z);
    const scale = 1.6 / (maxDimension || 1);
    clone.scale.setScalar(scale);
    clone.position.set(-center.x * scale, -bounds.min.y * scale, -center.z * scale);
    return clone;
  }, [scene]);

  return (
    <Bounds fit clip observe margin={1.5}>
      <Center>
        <primitive object={model} />
      </Center>
    </Bounds>
  );
}

function Loading() {
  return (
    <Html center>
      <div style={{ color: "rgba(247,246,240,0.85)", fontSize: 12, whiteSpace: "nowrap" }}>
        Loading pendulum model...
      </div>
    </Html>
  );
}

/**
 * Physically-connected pendulum rig: pivot group at the top of the support,
 * bob suspended along the string. Animating the rig keeps bob + thread
 * physically connected while the angle (and therefore the period) change.
 */
function PendulumRig({
  angleDeg,
  running,
  lengthM,
  gravity,
}: {
  angleDeg: number;
  running: boolean;
  lengthM: number;
  gravity: number;
}) {
  const bobRef = useRef<THREE.Group>(null!);
  const angleRef = useRef(angleDeg);
  const omegaRef = useRef(0);
  const runningRef = useRef(running);
  const lengthRef = useRef(lengthM);
  const gravityRef = useRef(gravity);
  const maxAngleRef = useRef(
    THREE.MathUtils.degToRad(Math.max(1, Math.min(30, angleDeg))),
  );

  useEffect(() => {
    angleRef.current = angleDeg;
    maxAngleRef.current = THREE.MathUtils.degToRad(Math.max(1, Math.min(30, angleDeg)));
  }, [angleDeg]);
  useEffect(() => {
    runningRef.current = running;
  }, [running]);
  useEffect(() => {
    lengthRef.current = lengthM;
  }, [lengthM]);
  useEffect(() => {
    gravityRef.current = gravity;
  }, [gravity]);

  useFrame((_state, delta) => {
    if (!runningRef.current) {
      // Parked: bob at bottom equilibrium, thread vertical.
      bobRef.current.position.set(0, -lengthRef.current, 0);
      bobRef.current.rotation.set(0, 0, 0);
      return;
    }
    const dt = Math.min(delta, 0.05);
    const theta = angleRef.current;
    const omega = omegaRef.current;
    const nextTheta = theta + omega * dt;
    const nextOmega = omega + (-gravityRef.current / lengthRef.current) * Math.sin(theta) * dt;
    angleRef.current = nextTheta;
    omegaRef.current = nextOmega;
    const clamped = Math.max(-maxAngleRef.current, Math.min(maxAngleRef.current, nextTheta));
    bobRef.current.position.set(
      lengthRef.current * Math.sin(clamped),
      -lengthRef.current * Math.cos(clamped),
      0,
    );
    bobRef.current.rotation.set(0, clamped, 0);
  });

  return (
    <group>
      <group ref={bobRef}>
        <PendulumModel />
      </group>
    </group>
  );
}

export default function PendulumViewer({
  angleDeg = 0,
  running = false,
  lengthM = 0.6,
  gravity = 9.81,
}: {
  angleDeg?: number;
  running?: boolean;
  lengthM?: number;
  gravity?: number;
}) {
  return (
    <div className="pendulum-viewer">
      <Canvas
        shadows
        dpr={[1, 1.5]}
        camera={{
          position: [1, 0.8, 1.5],
          fov: 45,
        }}
      >
        <color attach="background" args={["#101827"]} />
        <ambientLight intensity={1.5} />
        <directionalLight position={[5, 8, 5]} intensity={2} castShadow />
        <directionalLight position={[-4, 3, -4]} intensity={0.8} />
        <Suspense fallback={<Loading />}>
          <PendulumRig angleDeg={angleDeg} running={running} lengthM={lengthM} gravity={gravity} />
        </Suspense>
        <gridHelper args={[4, 20, "#64748b", "#334155"]} />
        <OrbitControls
          makeDefault
          enableDamping
          dampingFactor={0.05}
        />
      </Canvas>
    </div>
  );
}

useGLTF.preload("/models/cozy-science-lab/pendulum.glb");
