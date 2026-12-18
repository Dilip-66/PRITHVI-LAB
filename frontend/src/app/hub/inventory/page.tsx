"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ApiError } from "@/lib/api";
import { hubInventory } from "@/lib/equipment/equipment-api";
import { EmptyState, ErrorState, LoadingState } from "@/components/common/States";

const OP_TONE: Record<string, string> = {
  active: "t-chip t-chip--lime",
  maintenance: "t-chip",
  retired: "t-chip",
};

export default function HubInventoryPage() {
  const [kits, setKits] = useState<Awaited<ReturnType<typeof hubInventory>> | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setError(null);
    hubInventory()
      .then(setKits)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load the inventory."));
  };

  useEffect(load, []);

  if (error) {
    return <div className="t-content"><ErrorState title="Inventory unavailable" message={error} onRetry={load} /></div>;
  }
  if (!kits) {
    return <div className="t-content"><LoadingState label="Opening the inventory…" /></div>;
  }

  return (
    <div className="t-content" style={{ maxWidth: 1160 }}>
      <div className="t-section-head" style={{ marginBottom: 14 }}>
        <div>
          <span className="subject-pill">Hub inventory</span>
          <h1 className="subject-title" style={{ fontSize: "clamp(28px, 4vw, 42px)", marginTop: 8 }}>
            PHYSICAL <span className="accent">KITS</span>
          </h1>
          <p className="t-help" style={{ margin: "8px 0 0" }}>One row per physical asset. Demo records are marked — nothing here is verified real-world stock unless your hub adopts it.</p>
        </div>
      </div>

      {kits.length === 0 ? (
        <EmptyState title="No kits registered" sub="Register a kit or ask the network administrator to onboard your hub." />
      ) : (
        <div className="t-table-wrap">
          <table className="t-table">
            <thead>
              <tr><th>Kit</th><th>Subject</th><th>Condition</th><th>Inspection</th><th>Status</th><th>Components</th><th></th></tr>
            </thead>
            <tbody>
              {kits.map((kit) => (
                <tr key={kit.kit_id}>
                  <td>
                    <strong>{kit.kit_code}</strong>
                    <div className="t-help">{kit.name}{kit.is_demo ? " · DEMO" : ""}</div>
                  </td>
                  <td>{kit.subject}</td>
                  <td>{kit.condition}</td>
                  <td>{kit.inspection_status}</td>
                  <td><span className={OP_TONE[kit.operational_status] ?? "t-chip"}>{kit.operational_status}</span></td>
                  <td>{kit.component_count}</td>
                  <td><Link className="t-btn t-btn--ghost t-btn--sm" href={`/hub/inventory/${kit.kit_id}`}>Passport →</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
