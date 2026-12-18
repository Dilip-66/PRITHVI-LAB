"use client";

import { useEffect, useRef, useState } from "react";

const PARTICLE_COUNT = 150;

type Particle = {
  x: number;
  y: number;
  vx: number;
  vy: number;
  homeX: number;
  homeY: number;
  phase: number;
};

function phaseFor(tempC: number) {
  if (tempC < 25) return { name: "SOLID", note: "Particles locked in place, vibrating in position" };
  if (tempC < 70) return { name: "LIQUID", note: "Particles slide past each other — close but mobile" };
  return { name: "GAS", note: "Particles have broken free — fast, far apart, no fixed shape" };
}

export default function ParticleSim() {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const particlesRef = useRef<Particle[]>([]);
  const tempRef = useRef(20);
  const [temp, setTemp] = useState(20);


  useEffect(() => {
    tempRef.current = temp;
  }, [temp]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const resize = () => {
      const ratio = Math.min(window.devicePixelRatio || 1, 2);
      const { width } = canvas.getBoundingClientRect();
      const height = Math.round(width * 0.46);
      canvas.width = Math.round(width * ratio);
      canvas.height = Math.round(height * ratio);
      canvas.style.height = `${height}px`;
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
      seed();
    };

    const seed = () => {
      const width = canvas.getBoundingClientRect().width;
      const height = canvas.getBoundingClientRect().height;
      const cols = Math.ceil(Math.sqrt((PARTICLE_COUNT * width) / height));
      const rows = Math.ceil(PARTICLE_COUNT / cols);
      const gapX = width / (cols + 1);
      const gapY = height / (rows + 1);
      particlesRef.current = Array.from({ length: PARTICLE_COUNT }, (_, i) => ({
        x: ((i % cols) + 1) * gapX,
        y: (Math.floor(i / cols) + 1) * gapY,
        vx: (Math.random() - 0.5) * 0.6,
        vy: (Math.random() - 0.5) * 0.6,
        homeX: ((i % cols) + 1) * gapX,
        homeY: (Math.floor(i / cols) + 1) * gapY,
        phase: Math.random() * Math.PI * 2,
      }));
    };

    resize();
    window.addEventListener("resize", resize);

    let raf = 0;
    let last = performance.now();

    const tick = (now: number) => {
      const dt = Math.min(0.05, (now - last) / 1000);
      last = now;
      const width = canvas.getBoundingClientRect().width;
      const height = canvas.getBoundingClientRect().height;
      const t = tempRef.current;
      const mode = t < 25 ? "solid" : t < 70 ? "liquid" : "gas";

      ctx.clearRect(0, 0, width, height);

      // Container
      ctx.strokeStyle = "rgba(22,22,22,0.22)";
      ctx.lineWidth = 2;
      ctx.strokeRect(1, 1, width - 2, height - 2);

      for (const p of particlesRef.current) {
        if (mode === "solid") {
          const amp = 1.5 + (t / 25) * 4;
          p.phase += dt * 8;
          p.x = p.homeX + Math.sin(p.phase) * amp;
          p.y = p.homeY + Math.cos(p.phase * 1.13) * amp;
        } else {
          const speed =
            mode === "liquid"
              ? 22 + ((t - 25) / 45) * 46
              : 95 + ((t - 70) / 30) * 115;

          // Wander + wall bounce
          p.vx += (Math.random() - 0.5) * speed * dt * 2.4;
          p.vy += (Math.random() - 0.5) * speed * dt * 2.4;
          const mag = Math.hypot(p.vx, p.vy) || 1;
          const cap = mode === "liquid" ? 42 + ((t - 25) / 45) * 55 : 150 + ((t - 70) / 30) * 130;
          if (mag > cap) {
            p.vx = (p.vx / mag) * cap;
            p.vy = (p.vy / mag) * cap;
          }
          p.x += p.vx * dt;
          p.y += p.vy * dt;
          if (p.x < 8) { p.x = 8; p.vx = Math.abs(p.vx); }
          if (p.x > width - 8) { p.x = width - 8; p.vx = -Math.abs(p.vx); }
          if (p.y < 8) { p.y = 8; p.vy = Math.abs(p.vy); }
          if (p.y > height - 8) { p.y = height - 8; p.vy = -Math.abs(p.vy); }
        }
      }

      for (const p of particlesRef.current) {
        ctx.beginPath();
        if (mode === "solid") ctx.fillStyle = "#16a34a";
        else if (mode === "liquid") ctx.fillStyle = "#15803d";
        else ctx.fillStyle = "#f0fdf4";
        ctx.arc(p.x, p.y, mode === "gas" ? 4.6 : 5.4, 0, Math.PI * 2);
        ctx.fill();
      }

      raf = requestAnimationFrame(tick);
    };

    raf = requestAnimationFrame(tick);

    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("resize", resize);
    };
  }, []);

  const phase = phaseFor(temp);

  return (
    <div className="lab-panel" style={{ borderColor: "rgba(74,222,128,0.35)" }}>
      <h3 className="lab-panel-title" style={{ color: "var(--subject)" }}>
        States of Matter — particle view
      </h3>
      <p style={{ margin: "0 0 12px", color: "rgba(22,22,22,0.75)", fontSize: 14 }}>
        Drag the temperature. Same particles — three different behaviours.
        This is the kinetic theory of matter, running in front of you.
      </p>
      <canvas
        ref={canvasRef}
        style={{
          width: "100%",
          display: "block",
          borderRadius: 14,
          background: "#06231a",
        }}
        aria-label="Animated particles changing between solid, liquid and gas"
      />
      <label className="lab-label" htmlFor="particle-temp">
        Temperature: {temp} °C
      </label>
      <input
        id="particle-temp"
        className="slider"
        type="range"
        min={0}
        max={100}
        step={1}
        value={temp}
        onChange={(event) => setTemp(Number(event.target.value))}
      />
      <p style={{ margin: "10px 0 0", fontSize: 14, color: "rgba(22,22,22,0.75)" }}>
        <strong>{phase.name}</strong> — {phase.note}
      </p>
    </div>
  );
}
