
"use client";

import { LabCanvas, Asset } from "@/components/LabCanvas";
import * as THREE from "three";

function PhysicsRoom() {
  return (
    <group>
      {/* Industrial concrete floor */}
      <mesh
        rotation={[-Math.PI / 2, 0, 0]}
        position={[0, -0.12, 0]}
        receiveShadow
      >
        <planeGeometry args={[18, 14]} />
        <meshStandardMaterial color="#3d3d3d" roughness={0.9} metalness={0.2} />
      </mesh>

      {/* Floor trim */}
      <mesh position={[0, -0.04, -6.6]}>
        <boxGeometry args={[18, 0.2, 0.4]} />
        <meshStandardMaterial color="#1a1a1a" />
      </mesh>

      {/* Dark metal back wall */}
      <mesh position={[0, 3.4, -6.7]} receiveShadow>
        <boxGeometry args={[18, 7, 0.3]} />
        <meshStandardMaterial color="#2a2a2a" roughness={0.85} metalness={0.4} />
      </mesh>

      {/* Left wall */}
      <mesh position={[-8.9, 3.4, 0]}>
        <boxGeometry args={[0.3, 7, 14]} />
        <meshStandardMaterial color="#333333" roughness={0.9} metalness={0.3} />
      </mesh>

      {/* Right wall */}
      <mesh position={[8.9, 3.4, 0]}>
        <boxGeometry args={[0.3, 7, 14]} />
        <meshStandardMaterial color="#333333" roughness={0.9} metalness={0.3} />
      </mesh>

      {/* Exposed ceiling beams - industrial */}
      {[-6, -2, 2, 6].map((z) => (
        <mesh key={z} position={[0, 6.6, z]}>
          <boxGeometry args={[17.7, 0.25, 0.25]} />
          <meshStandardMaterial color="#1a1a1a" roughness={0.95} />
        </mesh>
      ))}

      {/* Windows - industrial steel frame */}
      {[-4.5, -1.5, 1.5, 4.5].map((x) => (
        <group key={x} position={[x, 4.0, -6.55]}>
          <mesh>
            <boxGeometry args={[2.6, 2.4, 0.1]} />
            <meshStandardMaterial color="#1a1a1a" roughness={0.9} />
          </mesh>
          <mesh position={[0, 0, -0.1]}>
            <boxGeometry args={[2.8, 2.6, 0.15]} />
            <meshStandardMaterial color="#4a5a6a" roughness={0.1} metalness={0.9} />
          </mesh>
          <mesh position={[0, 0, 0.08]}>
            <boxGeometry args={[0.08, 2.4, 0.05]} />
            <meshStandardMaterial color="#1a1a1a" />
          </mesh>
          <mesh position={[0, 0, 0.08]}>
            <boxGeometry args={[2.6, 0.08, 0.05]} />
            <meshStandardMaterial color="#1a1a1a" />
          </mesh>
        </group>
      ))}

      {/* Main experiment display board - dark metal */}
      <mesh position={[0, 2.6, -6.58]}>
        <boxGeometry args={[4.0, 1.4, 0.15]} />
        <meshStandardMaterial color="#1a2a3a" roughness={0.7} metalness={0.5} />
      </mesh>

      <mesh position={[0, 2.6, -6.68]}>
        <boxGeometry args={[4.15, 1.52, 0.08]} />
        <meshStandardMaterial color="#0d0d0d" />
      </mesh>

      {/* Harsh industrial ceiling lights */}
      {[-5, 0, 5].map((x) => (
        <group key={x} position={[x, 6.3, 0]}>
          <mesh>
            <boxGeometry args={[2.4, 0.12, 1.0]} />
            <meshStandardMaterial
              color="#1a1a1a"
              roughness={0.9}
              metalness={0.8}
            />
          </mesh>
          <pointLight
            position={[0, -0.4, 0]}
            intensity={80}
            distance={12}
            color="#e8f4fd"
          />
        </group>
      ))}

      {/* Wall-mounted equipment shelves */}
      {[-6.2, 6.2].map((x) => (
        <group key={x} position={[x, 2.2, -6.4]}>
          <mesh>
            <boxGeometry args={[2.0, 0.14, 0.65]} />
            <meshStandardMaterial color="#2a2a2a" roughness={0.9} metalness={0.4} />
          </mesh>
          <mesh position={[0, 0.6, -0.22]}>
            <boxGeometry args={[2.0, 0.1, 0.14]} />
            <meshStandardMaterial color="#1a1a1a" roughness={0.95} />
          </mesh>
        </group>
      ))}
    </group>
  );
}

function PhysicsBenches() {
  return (
    <group>
      {/* Central heavy experiment bench */}
      <Asset
        file="lab-bench.glb"
        position={[0, 0, 0.1]}
        fit={2.8}
      />

      {/* Left workbench */}
      <Asset
        file="lab-bench.glb"
        position={[-4.6, 0, -1.8]}
        fit={2.8}
        rotation={[0, Math.PI / 2, 0]}
      />

      {/* Right workbench */}
      <Asset
        file="lab-bench.glb"
        position={[4.6, 0, -1.8]}
        fit={2.8}
        rotation={[0, -Math.PI / 2, 0]}
      />
    </group>
  );
}

function PhysicsEquipment() {
  return (
    <group>
      {/* Central pendulum station */}
      <Asset
        file="pendulum.glb"
        position={[0, 0.95, 0.1]}
        fit={1.2}
      />

      <Asset
        file="retort-stand.glb"
        position={[-1.2, 0.95, 0.15]}
        fit={0.9}
      />

      {/* Left bench - motion & optics */}
      <Asset
        file="newtons-cradle.glb"
        position={[-4.6, 0.95, -1.8]}
        fit={1.0}
      />

      <Asset
        file="glass-prism.glb"
        position={[-4.15, 0.95, -1.3]}
        fit={0.55}
      />

      <Asset
        file="beaker.glb"
        position={[-5.05, 0.95, -1.3]}
        fit={0.55}
      />

      {/* Right bench - electricity & energy */}
      <Asset
        file="tesla-coil.glb"
        position={[4.6, 0.95, -1.8]}
        fit={1.1}
      />

      <Asset
        file="van-de-graaff-generator.glb"
        position={[5.0, 0.95, -1.0]}
        fit={1.1}
      />

      <Asset
        file="gravity-well.glb"
        position={[3.6, 0.95, -2.2]}
        fit={1.2}
      />

      {/* Upper shelf - atomic & molecular physics */}
      <Asset
        file="atom-model.glb"
        position={[-6.2, 2.35, -6.0]}
        fit={0.85}
      />

      <Asset
        file="bohr-model.glb"
        position={[6.2, 2.35, -6.0]}
        fit={0.85}
      />
    </group>
  );
}

export default function PhysicsLab() {
  return (
    <div className="relative h-full w-full overflow-hidden bg-[#1a1a1a]">
      <LabCanvas
        backgroundColor="#2a2a2a"
        fogColor="#2a2a2a"
        cameraPosition={[11, 9, 14]}
        ambientIntensity={1.2}
      >
        <PhysicsRoom />
        <PhysicsBenches />
        <PhysicsEquipment />
      </LabCanvas>
    </div>
  );
}
