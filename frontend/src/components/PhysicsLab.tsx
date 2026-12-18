
"use client";

import { Suspense, useMemo } from "react";
import { Canvas } from "@react-three/fiber";
import { Html, OrbitControls, useGLTF } from "@react-three/drei";
import * as THREE from "three";

const MODEL_PATH = "/models/cozy-science-lab/";

type AssetProps = {
  file: string;
  position: [number, number, number];
  fit: number;
  rotation?: [number, number, number];
};

function Asset({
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

function Room() {
  return (
    <group>
      {/* Floor */}
      <mesh
        rotation={[-Math.PI / 2, 0, 0]}
        position={[0, -0.12, 0]}
        receiveShadow
      >
        <planeGeometry args={[15, 12]} />
        <meshStandardMaterial color="#b8aa91" roughness={0.82} />
      </mesh>

      {/* Floor border */}
      <mesh position={[0, -0.04, -5.8]}>
        <boxGeometry args={[15, 0.18, 0.3]} />
        <meshStandardMaterial color="#665b50" />
      </mesh>

      {/* Back wall */}
      <mesh position={[0, 3.2, -5.9]} receiveShadow>
        <boxGeometry args={[15, 6.5, 0.25]} />
        <meshStandardMaterial color="#d8dfd7" roughness={0.9} />
      </mesh>

      {/* Left wall */}
      <mesh position={[-7.45, 3.2, 0]}>
        <boxGeometry args={[0.25, 6.5, 12]} />
        <meshStandardMaterial color="#c5d0c9" />
      </mesh>

      {/* Right wall */}
      <mesh position={[7.45, 3.2, 0]}>
        <boxGeometry args={[0.25, 6.5, 12]} />
        <meshStandardMaterial color="#c5d0c9" />
      </mesh>

      {/* Ceiling beams */}
      {[-5, -2, 1, 4].map((z) => (
        <mesh key={z} position={[0, 6.35, z]}>
          <boxGeometry args={[14.7, 0.15, 0.16]} />
          <meshStandardMaterial color="#8b938b" />
        </mesh>
      ))}

      {/* Windows on the back wall */}
      {[-4.7, -1.6, 1.6, 4.7].map((x) => (
        <group key={x} position={[x, 3.8, -5.72]}>
          <mesh>
            <boxGeometry args={[2.35, 2.2, 0.08]} />
            <meshStandardMaterial
              color="#8dc7d6"
              roughness={0.2}
              metalness={0.15}
            />
          </mesh>

          <mesh position={[0, 0, -0.08]}>
            <boxGeometry args={[2.5, 2.35, 0.12]} />
            <meshStandardMaterial color="#f0eee4" />
          </mesh>

          <mesh position={[0, 0, 0.07]}>
            <boxGeometry args={[0.07, 2.2, 0.04]} />
            <meshStandardMaterial color="#e7e2d6" />
          </mesh>

          <mesh position={[0, 0, 0.07]}>
            <boxGeometry args={[2.35, 0.07, 0.04]} />
            <meshStandardMaterial color="#e7e2d6" />
          </mesh>
        </group>
      ))}

      {/* Main experiment display board */}
      <mesh position={[0, 2.5, -5.68]}>
        <boxGeometry args={[3.5, 1.25, 0.12]} />
        <meshStandardMaterial color="#244d49" roughness={0.8} />
      </mesh>

      {/* Display board frame */}
      <mesh position={[0, 2.5, -5.76]}>
        <boxGeometry args={[3.62, 1.34, 0.06]} />
        <meshStandardMaterial color="#795b3e" />
      </mesh>

      {/* Ceiling lights */}
      {[-4, 0, 4].map((x) => (
        <group key={x} position={[x, 6.05, 0]}>
          <mesh>
            <boxGeometry args={[2, 0.08, 0.8]} />
            <meshStandardMaterial
              color="#fff4d6"
              emissive="#fff0c2"
              emissiveIntensity={0.65}
            />
          </mesh>
          <pointLight
            position={[0, -0.3, 0]}
            intensity={65}
            distance={9}
            color="#fff0d5"
          />
        </group>
      ))}

      {/* Wall-mounted shelves */}
      {[-5.7, 5.7].map((x) => (
        <group key={x} position={[x, 2.1, -5.55]}>
          <mesh>
            <boxGeometry args={[1.7, 0.12, 0.55]} />
            <meshStandardMaterial color="#806347" />
          </mesh>
          <mesh position={[0, 0.55, -0.18]}>
            <boxGeometry args={[1.7, 0.08, 0.12]} />
            <meshStandardMaterial color="#806347" />
          </mesh>
        </group>
      ))}
    </group>
  );
}

function Benches() {
  return (
    <group>
      {/* Main experiment bench */}
      <Asset
        file="lab-bench.glb"
        position={[0, 0, 0.1]}
        fit={2.5}
      />

      {/* Left bench */}
      <Asset
        file="lab-bench.glb"
        position={[-4.1, 0, -1.6]}
        fit={2.5}
        rotation={[0, Math.PI / 2, 0]}
      />

      {/* Right bench */}
      <Asset
        file="lab-bench.glb"
        position={[4.1, 0, -1.6]}
        fit={2.5}
        rotation={[0, -Math.PI / 2, 0]}
      />
    </group>
  );
}

function Equipment() {
  return (
    <group>
      {/* Central pendulum station */}
      <Asset
        file="pendulum.glb"
        position={[0, 0.95, 0.1]}
        fit={1.15}
      />

      <Asset
        file="retort-stand.glb"
        position={[-1.05, 0.95, 0.15]}
        fit={0.8}
      />

      {/* Left experiment bench */}
      <Asset
        file="newtons-cradle.glb"
        position={[-4.1, 0.95, -1.6]}
        fit={0.9}
      />

      <Asset
        file="glass-prism.glb"
        position={[-3.65, 0.95, -1.1]}
        fit={0.48}
      />

      <Asset
        file="beaker.glb"
        position={[-4.5, 0.95, -1.1]}
        fit={0.48}
      />

      {/* Right experiment bench */}
      <Asset
        file="tesla-coil.glb"
        position={[4.1, 0.95, -1.6]}
        fit={1.0}
      />

      <Asset
        file="van-de-graaff-generator.glb"
        position={[4.5, 0.95, -0.8]}
        fit={1.0}
      />

      {/* Chemistry equipment */}
      <Asset
        file="bunsen-burner.glb"
        position={[3.5, 0.95, -1.1]}
        fit={0.55}
      />

      <Asset
        file="erlenmeyer-flask.glb"
        position={[4.8, 0.95, -1.15]}
        fit={0.48}
      />

      <Asset
        file="graduated-cylinder.glb"
        position={[3.75, 0.95, -2.1]}
        fit={0.55}
      />

      {/* Educational display models */}
      <Asset
        file="atom-model.glb"
        position={[-5.7, 2.25, -5.25]}
        fit={0.75}
      />

      <Asset
        file="water-molecule.glb"
        position={[5.7, 2.25, -5.25]}
        fit={0.65}
      />
    </group>
  );
}

function LabScene() {
  return (
    <>
      <color attach="background" args={["#9fb6bd"]} />
      <fog attach="fog" args={["#9fb6bd", 17, 32]} />

      <ambientLight intensity={1.5} />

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

      <Room />
      <Benches />

      <Suspense
        fallback={
          <Html center>
            <div className="rounded-lg bg-[#161616] px-5 py-3 text-[#f7f6f0]">
              Loading laboratory equipment...
            </div>
          </Html>
        }
      >
        <Equipment />
      </Suspense>
    </>
  );
}

export default function PhysicsLab() {
  return (
    <div className="relative h-full min-h-[420px] w-full overflow-hidden bg-[#9fb6bd]">
      <div className="pointer-events-none absolute left-5 top-5 z-10">
        <div className="rounded-xl border border-[#161616] bg-[#161616] px-4 py-3 text-[#f7f6f0] shadow-xl">
          <p className="text-xs font-semibold tracking-[0.2em] text-[#c8ff2e]">
            PRITHVI LAB
          </p>
          <p className="mt-1 text-lg font-bold">Physics Laboratory</p>
          <p className="text-xs text-slate-300">
            Interactive 3D Environment
          </p>
        </div>
      </div>

      <div className="pointer-events-none absolute bottom-5 left-5 z-10 rounded-lg bg-[#161616]/90 px-4 py-2 text-xs text-[#f7f6f0]">
        Drag: Rotate · Scroll: Zoom · Right-click: Pan
      </div>

      <Canvas
        shadows
        dpr={[1, 1.5]}
        camera={{
          position: [10, 8, 13],
          fov: 48,
          near: 0.1,
          far: 100,
        }}
      >
        <LabScene />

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
    </div>
  );
}
