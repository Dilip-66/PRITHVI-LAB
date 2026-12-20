
"use client";

import { LabCanvas, Asset } from "@/components/LabCanvas";
import * as THREE from "three";

function ChemistryRoom() {
  return (
    <group>
      {/* Sterile white epoxy floor */}
      <mesh
        rotation={[-Math.PI / 2, 0, 0]}
        position={[0, -0.12, 0]}
        receiveShadow
      >
        <planeGeometry args={[16, 13]} />
        <meshStandardMaterial color="#f8fafc" roughness={0.3} metalness={0.1} />
      </mesh>

      {/* Floor cove */}
      <mesh position={[0, -0.04, -6.1]}>
        <boxGeometry args={[16, 0.16, 0.3]} />
        <meshStandardMaterial color="#e2e8f0" roughness={0.4} />
      </mesh>

      {/* Clean white back wall */}
      <mesh position={[0, 3.3, -6.2]} receiveShadow>
        <boxGeometry args={[16, 6.8, 0.25]} />
        <meshStandardMaterial color="#ffffff" roughness={0.7} />
      </mesh>

      {/* Left wall */}
      <mesh position={[-7.9, 3.3, 0]}>
        <boxGeometry args={[0.25, 6.8, 13]} />
        <meshStandardMaterial color="#f1f5f9" roughness={0.6} />
      </mesh>

      {/* Right wall */}
      <mesh position={[7.9, 3.3, 0]}>
        <boxGeometry args={[0.25, 6.8, 13]} />
        <meshStandardMaterial color="#f1f5f9" roughness={0.6} />
      </mesh>

      {/* Clean ceiling beams */}
      {[-5, -1.5, 2, 5.5].map((z) => (
        <mesh key={z} position={[0, 6.4, z]}>
          <boxGeometry args={[15.7, 0.14, 0.16]} />
          <meshStandardMaterial color="#cbd5e1" roughness={0.7} />
        </mesh>
      ))}

      {/* Windows - clean grid */}
      {[-4.2, -1.4, 1.4, 4.2].map((x) => (
        <group key={x} position={[x, 3.9, -6.05]}>
          <mesh>
            <boxGeometry args={[2.4, 2.0, 0.08]} />
            <meshStandardMaterial color="#94a3b8" roughness={0.2} metalness={0.6} />
          </mesh>
          <mesh position={[0, 0, -0.08]}>
            <boxGeometry args={[2.55, 2.15, 0.12]} />
            <meshStandardMaterial color="#f8fafc" roughness={0.1} />
          </mesh>
          <mesh position={[0, 0, 0.06]}>
            <boxGeometry args={[0.06, 2.0, 0.04]} />
            <meshStandardMaterial color="#cbd5e1" />
          </mesh>
          <mesh position={[0, 0, 0.06]}>
            <boxGeometry args={[2.4, 0.06, 0.04]} />
            <meshStandardMaterial color="#cbd5e1" />
          </mesh>
        </group>
      ))}

      {/* Main experiment display board - clinical teal */}
      <mesh position={[0, 2.6, -6.08]}>
        <boxGeometry args={[3.8, 1.3, 0.12]} />
        <meshStandardMaterial color="#0f766e" roughness={0.6} />
      </mesh>

      <mesh position={[0, 2.6, -6.18]}>
        <boxGeometry args={[3.92, 1.4, 0.06]} />
        <meshStandardMaterial color="#134e4a" />
      </mesh>

      {/* Bright clinical ceiling lights */}
      {[-4.5, 0, 4.5].map((x) => (
        <group key={x} position={[x, 6.15, 0]}>
          <mesh>
            <boxGeometry args={[2.2, 0.06, 0.9]} />
            <meshStandardMaterial color="#e2e8f0" roughness={0.3} />
          </mesh>
          <pointLight
            position={[0, -0.3, 0]}
            intensity={70}
            distance={11}
            color="#fdfdf8"
          />
        </group>
      ))}

      {/* Wall-mounted reagent shelves */}
      {[-6.4, 6.4].map((x) => (
        <group key={x} position={[x, 2.0, -5.95]}>
          <mesh>
            <boxGeometry args={[1.8, 0.1, 0.5]} />
            <meshStandardMaterial color="#cbd5e1" roughness={0.5} />
          </mesh>
          <mesh position={[0, 0.52, -0.16]}>
            <boxGeometry args={[1.8, 0.07, 0.1]} />
            <meshStandardMaterial color="#94a3b8" roughness={0.6} />
          </mesh>
        </group>
      ))}
    </group>
  );
}

function ChemistryBenches() {
  return (
    <group>
      {/* Central experiment bench */}
      <Asset
        file="lab-bench.glb"
        position={[0, 0, 0.1]}
        fit={2.6}
      />

      {/* Left bench */}
      <Asset
        file="lab-bench.glb"
        position={[-4.2, 0, -1.7]}
        fit={2.6}
        rotation={[0, Math.PI / 2, 0]}
      />

      {/* Right bench */}
      <Asset
        file="lab-bench.glb"
        position={[4.2, 0, -1.7]}
        fit={2.6}
        rotation={[0, -Math.PI / 2, 0]}
      />
    </group>
  );
}

function ChemistryEquipment() {
  return (
    <group>
      {/* Central titration station */}
      <Asset
        file="burette.glb"
        position={[0, 0.95, 0.1]}
        fit={1.0}
      />

      <Asset
        file="retort-stand.glb"
        position={[-1.1, 0.95, 0.15]}
        fit={0.9}
      />

      {/* Left bench - liquids & solutions */}
      <Asset
        file="beaker.glb"
        position={[-4.2, 0.95, -1.7]}
        fit={0.6}
      />

      <Asset
        file="erlenmeyer-flask.glb"
        position={[-3.75, 0.95, -1.2]}
        fit={0.55}
      />

      <Asset
        file="graduated-cylinder.glb"
        position={[-4.65, 0.95, -1.2]}
        fit={0.6}
        rotation={[0, Math.PI / 4, 0]}
      />

      {/* Right bench - reactions & heat */}
      <Asset
        file="round-bottom-flask.glb"
        position={[4.2, 0.95, -1.7]}
        fit={0.65}
      />

      <Asset
        file="bunsen-burner.glb"
        position={[4.6, 0.95, -0.9]}
        fit={0.6}
      />

      <Asset
        file="petri-dish.glb"
        position={[4.9, 0.95, -1.25]}
        fit={0.55}
      />

      <Asset
        file="lab-funnel.glb"
        position={[3.35, 0.95, -2.2]}
        fit={0.6}
      />

      {/* Upper shelf - molecular models */}
      <Asset
        file="molecule-kit.glb"
        position={[-6.4, 2.2, -5.7]}
        fit={0.9}
      />

      <Asset
        file="atom-model.glb"
        position={[6.4, 2.2, -5.7]}
        fit={0.85}
      />
    </group>
  );
}

export default function ChemistryLab() {
  return (
    <div className="relative h-full w-full overflow-hidden bg-[#f8fafc]">
      <LabCanvas
        backgroundColor="#f1f5f9"
        fogColor="#f1f5f9"
        cameraPosition={[10, 8.5, 13]}
        ambientIntensity={1.8}
      >
        <ChemistryRoom />
        <ChemistryBenches />
        <ChemistryEquipment />
      </LabCanvas>
    </div>
  );
}
