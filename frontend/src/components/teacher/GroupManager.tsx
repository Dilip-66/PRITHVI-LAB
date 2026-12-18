"use client";

import { useEffect, useState } from "react";
import {
  listInvestigationGroups,
  createInvestigationGroup,
  bulkCreateInvestigationGroups,
  renameInvestigationGroup,
  archiveInvestigationGroup,
  addInvestigationMember,
  removeInvestigationMember,
  moveInvestigationMember,
  distributeStudents,
  assignGroupRoles,
  rotateGroupRoles,
  ApiError,
  type InvestigationGroupView,
} from "@/lib/api";

const ROLE_OPTIONS = ["experimenter", "recorder", "observer", "explainer"] as const;

const ROLE_LABELS: Record<string, string> = {
  experimenter: "Experimenter",
  recorder: "Recorder",
  observer: "Observer",
  explainer: "Explainer",
};

export function GroupManager({ sessionId }: { sessionId: string }) {
  const [groups, setGroups] = useState<InvestigationGroupView[] | null>(null);
  const [banner, setBanner] = useState<{ kind: "error" | "ok"; text: string } | null>(null);
  const [busy, setBusy] = useState<string | null>(null);

  const [newGroupName, setNewGroupName] = useState("");
  const [bulkCount, setBulkCount] = useState(3);
  const [bulkPrefix, setBulkPrefix] = useState("Group");
  const [rosterNames, setRosterNames] = useState("");
  const [groupSize, setGroupSize] = useState(4);
  const [renameDraft, setRenameDraft] = useState<Record<string, string>>({});
  const [memberDraft, setMemberDraft] = useState<Record<string, string>>({});
  const [moveDraft, setMoveDraft] = useState<Record<string, string>>({});
  const [roleDraft, setRoleDraft] = useState<Record<string, Record<string, string>>>({});

  const refresh = async () => {
    try {
      const data = await listInvestigationGroups(sessionId);
      setGroups(data);
      setRoleDraft((previous) => {
        const next = { ...previous };
        for (const group of data) {
          const draft = { ...(next[group.group_id] ?? {}) };
          for (const member of group.members) {
            draft[member.actor_id] = draft[member.actor_id] ?? member.role ?? "";
          }
          next[group.group_id] = draft;
        }
        return next;
      });
    } catch (error) {
      setBanner({ kind: "error", text: error instanceof ApiError ? error.message : "Could not load groups." });
    }
  };

  useEffect(() => {
    void refresh();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sessionId]);

  const run = async (key: string, operation: () => Promise<unknown>, success: string) => {
    setBusy(key);
    setBanner(null);
    try {
      await operation();
      await refresh();
      setBanner({ kind: "ok", text: success });
    } catch (error) {
      setBanner({ kind: "error", text: error instanceof ApiError ? error.message : "Something went wrong." });
    } finally {
      setBusy(null);
    }
  };

  const handleCreateGroup = () => {
    const name = newGroupName.trim();
    if (!name) return;
    void run("create", () => createInvestigationGroup(sessionId, name), `Group “${name}” created.`);
    setNewGroupName("");
  };

  const handleBulkCreate = () => {
    void run(
      "bulk",
      () => bulkCreateInvestigationGroups(sessionId, bulkCount, bulkPrefix.trim() || "Group"),
      `${bulkCount} groups created.`,
    );
  };

  const handleDistribute = () => {
    const names = rosterNames.split("\n").map((line) => line.trim()).filter(Boolean);
    if (names.length === 0) {
      setBanner({ kind: "error", text: "Paste at least one student name (one per line)." });
      return;
    }
    void run(
      "distribute",
      () => distributeStudents(sessionId, names, groupSize),
      `${names.length} students distributed into groups.`,
    );
  };

  const handleSaveRoles = (group: InvestigationGroupView) => {
    const draft = roleDraft[group.group_id] ?? {};
    const assignments = group.members
      .filter((member) => (draft[member.actor_id] ?? "") !== "")
      .map((member) => ({ actor_id: member.actor_id, role: draft[member.actor_id] }));
    if (assignments.length === 0) {
      setBanner({ kind: "error", text: "Select at least one role to save." });
      return;
    }
    void run(
      `roles-${group.group_id}`,
      () => assignGroupRoles(sessionId, group.group_id, assignments),
      `Roles updated for ${group.name}.`,
    );
  };

  const handleRotateRoles = (group: InvestigationGroupView) => {
    void run(
      `rotate-${group.group_id}`,
      () => rotateGroupRoles(sessionId, group.group_id, 1),
      `Roles rotated in ${group.name}.`,
    );
  };

  const handleArchive = (group: InvestigationGroupView) => {
    if (!window.confirm(`Archive ${group.name}? Its members will be released and the group will stop accepting work.`)) return;
    void run(`archive-${group.group_id}`, () => archiveInvestigationGroup(sessionId, group.group_id), `${group.name} archived.`);
  };

  const handleRename = (group: InvestigationGroupView) => {
    const name = (renameDraft[group.group_id] ?? "").trim();
    if (!name) return;
    void run(`rename-${group.group_id}`, () => renameInvestigationGroup(sessionId, group.group_id, name), "Group renamed.");
    setRenameDraft((draft) => ({ ...draft, [group.group_id]: "" }));
  };

  const handleAddMember = (group: InvestigationGroupView) => {
    const name = (memberDraft[group.group_id] ?? "").trim();
    if (!name) return;
    void run(`add-${group.group_id}`, () => addInvestigationMember(sessionId, group.group_id, name), `${name} added to ${group.name}.`);
    setMemberDraft((draft) => ({ ...draft, [group.group_id]: "" }));
  };

  const handleRemoveMember = (group: InvestigationGroupView, actorId: string) => {
    void run(`remove-${actorId}`, () => removeInvestigationMember(sessionId, group.group_id, actorId), "Student removed from the group.");
  };

  const handleMoveMember = (group: InvestigationGroupView, actorId: string) => {
    const target = moveDraft[`${group.group_id}:${actorId}`];
    if (!target) return;
    void run(
      `move-${actorId}`,
      () => moveInvestigationMember(sessionId, group.group_id, actorId, target),
      "Student moved.",
    );
    setMoveDraft((draft) => ({ ...draft, [`${group.group_id}:${actorId}`]: "" }));
  };

  if (!groups) {
    return (
      <div className="t-loading" role="status"><div className="t-spinner" /><p className="t-empty-sub" style={{ margin: 0 }}>Loading groups…</p></div>
    );
  }

  const otherGroups = (currentId: string) => groups.filter((group) => group.group_id !== currentId && group.status === "active");

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      {banner ? (
        <div className={`lab-banner lab-banner--${banner.kind}`} role="status" style={{ margin: 0 }}>
          {banner.text}
        </div>
      ) : null}

      {/* ------- Create + distribute ------- */}
      <div className="t-grid-2">
        <section className="lab-panel" aria-labelledby="create-groups">
          <h2 id="create-groups" className="lab-panel-title" style={{ fontSize: 19 }}>Create groups</h2>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
            <input
              className="t-input"
              style={{ flex: 1, minWidth: 160 }}
              placeholder="Group name, e.g. Gravity Squad"
              aria-label="New group name"
              value={newGroupName}
              onChange={(event) => setNewGroupName(event.target.value)}
              onKeyDown={(event) => event.key === "Enter" && handleCreateGroup()}
            />
            <button type="button" className="t-btn" disabled={busy !== null || !newGroupName.trim()} onClick={handleCreateGroup}>
              {busy === "create" ? "Adding…" : "Add group"}
            </button>
          </div>

          <div style={{ display: "flex", gap: 10, alignItems: "flex-end", marginTop: 14, flexWrap: "wrap" }}>
            <div className="t-field" style={{ marginBottom: 0 }}>
              <label className="t-label" htmlFor="bulk-count">How many</label>
              <input id="bulk-count" type="number" min={1} max={40} className="t-input" style={{ width: 90 }} value={bulkCount} onChange={(event) => setBulkCount(Math.max(1, Math.min(40, Number(event.target.value) || 1)))} />
            </div>
            <div className="t-field" style={{ marginBottom: 0 }}>
              <label className="t-label" htmlFor="bulk-prefix">Prefix</label>
              <input id="bulk-prefix" className="t-input" style={{ width: 140 }} value={bulkPrefix} onChange={(event) => setBulkPrefix(event.target.value)} />
            </div>
            <button type="button" className="t-btn t-btn--ghost" disabled={busy !== null} onClick={handleBulkCreate}>
              {busy === "bulk" ? "Creating…" : "Auto-create groups"}
            </button>
          </div>
        </section>

        <section className="lab-panel" aria-labelledby="distribute-students">
          <h2 id="distribute-students" className="lab-panel-title" style={{ fontSize: 19 }}>Distribute students automatically</h2>
          <label className="t-label" htmlFor="roster">Student names — one per line</label>
          <textarea
            id="roster"
            className="t-textarea"
            style={{ minHeight: 84 }}
            placeholder={"Asha\nRavi\nMeena\nDev\nKabir…"}
            value={rosterNames}
            onChange={(event) => setRosterNames(event.target.value)}
          />
          <div style={{ display: "flex", gap: 10, alignItems: "flex-end", marginTop: 10, flexWrap: "wrap" }}>
            <div className="t-field" style={{ marginBottom: 0 }}>
              <label className="t-label" htmlFor="group-size">Group size</label>
              <input id="group-size" type="number" min={1} max={12} className="t-input" style={{ width: 90 }} value={groupSize} onChange={(event) => setGroupSize(Math.max(1, Math.min(12, Number(event.target.value) || 1)))} />
            </div>
            <button type="button" className="t-btn" disabled={busy !== null} onClick={handleDistribute}>
              {busy === "distribute" ? "Distributing…" : "Distribute students"}
            </button>
          </div>
          <p className="t-help" style={{ margin: "8px 0 0" }}>
            Students are dealt round-robin into groups in order. Students already placed keep their group; new groups are created when capacity runs out. No one is dropped silently.
          </p>
        </section>
      </div>

      {/* ------- Group cards ------- */}
      {groups.length === 0 ? (
        <div className="t-empty">
          <div className="t-empty-title">No groups yet</div>
          <p className="t-empty-sub" style={{ margin: 0 }}>Create one group, auto-create several, or distribute your class list above.</p>
        </div>
      ) : (
        <div className="t-grid-2">
          {groups.map((group) => (
            <article key={group.group_id} className="t-card" aria-label={`Group ${group.name}`}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 10 }}>
                <div>
                  <h3 className="t-card-title">{group.name}</h3>
                  <p className="t-card-sub" style={{ margin: "2px 0 0" }}>
                    {group.member_count} member{group.member_count === 1 ? "" : "s"} · status {group.status}
                  </p>
                </div>
                <button type="button" className="t-btn t-btn--danger t-btn--sm" disabled={busy !== null} onClick={() => handleArchive(group)}>
                  Archive
                </button>
              </div>

              {/* Rename */}
              <div style={{ display: "flex", gap: 8 }}>
                <input
                  className="t-input"
                  style={{ flex: 1 }}
                  placeholder="Rename group…"
                  aria-label={`Rename ${group.name}`}
                  value={renameDraft[group.group_id] ?? ""}
                  onChange={(event) => setRenameDraft((draft) => ({ ...draft, [group.group_id]: event.target.value }))}
                />
                <button type="button" className="t-btn t-btn--ghost t-btn--sm" disabled={busy !== null || !(renameDraft[group.group_id] ?? "").trim()} onClick={() => handleRename(group)}>
                  Rename
                </button>
              </div>

              {/* Members + roles */}
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {group.members.length === 0 ? (
                  <p className="t-help" style={{ margin: 0 }}>No students yet — add them below or distribute a class list.</p>
                ) : (
                  group.members.map((member) => (
                    <div key={member.actor_id} style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
                      <span style={{ flex: "1 1 120px", minWidth: 110, fontWeight: 600, fontSize: 13.5 }}>
                        {member.display_name}
                        {member.is_leader ? <span className="t-chip t-chip--lime" style={{ marginLeft: 6, fontSize: 10 }}>LEADER</span> : null}
                      </span>
                      <select
                        className="t-select"
                        style={{ width: 140, padding: "8px 10px", fontSize: 12.5 }}
                        aria-label={`Role for ${member.display_name}`}
                        value={roleDraft[group.group_id]?.[member.actor_id] ?? ""}
                        onChange={(event) =>
                          setRoleDraft((draft) => ({
                            ...draft,
                            [group.group_id]: {
                              ...(draft[group.group_id] ?? {}),
                              [member.actor_id]: event.target.value,
                            },
                          }))
                        }
                      >
                        <option value="">No role</option>
                        {ROLE_OPTIONS.map((role) => (
                          <option key={role} value={role}>{ROLE_LABELS[role]}</option>
                        ))}
                      </select>
                      <select
                        className="t-select"
                        style={{ width: 110, padding: "8px 10px", fontSize: 12.5 }}
                        aria-label={`Move ${member.display_name} to another group`}
                        value={moveDraft[`${group.group_id}:${member.actor_id}`] ?? ""}
                        onChange={(event) => setMoveDraft((draft) => ({ ...draft, [`${group.group_id}:${member.actor_id}`]: event.target.value }))}
                      >
                        <option value="">Move to…</option>
                        {otherGroups(group.group_id).map((target) => (
                          <option key={target.group_id} value={target.group_id}>{target.name}</option>
                        ))}
                      </select>
                      {moveDraft[`${group.group_id}:${member.actor_id}`] ? (
                        <button type="button" className="t-btn t-btn--ghost t-btn--sm" onClick={() => handleMoveMember(group, member.actor_id)}>
                          Move
                        </button>
                      ) : null}
                      <button type="button" className="t-btn t-btn--ghost t-btn--sm" aria-label={`Remove ${member.display_name} from ${group.name}`} onClick={() => handleRemoveMember(group, member.actor_id)}>
                        ✕
                      </button>
                    </div>
                  ))
                )}
              </div>

              <div style={{ display: "flex", gap: 10, flexWrap: "wrap", borderTop: "1px solid rgba(22,22,22,0.12)", paddingTop: 12 }}>
                <input
                  className="t-input"
                  style={{ flex: 1, minWidth: 140 }}
                  placeholder="Student name…"
                  aria-label={`Add a student to ${group.name}`}
                  value={memberDraft[group.group_id] ?? ""}
                  onChange={(event) => setMemberDraft((draft) => ({ ...draft, [group.group_id]: event.target.value }))}
                  onKeyDown={(event) => event.key === "Enter" && handleAddMember(group)}
                />
                <button type="button" className="t-btn t-btn--ghost t-btn--sm" disabled={busy !== null || !(memberDraft[group.group_id] ?? "").trim()} onClick={() => handleAddMember(group)}>
                  Add
                </button>
                <button type="button" className="t-btn t-btn--sm" disabled={busy !== null} onClick={() => handleSaveRoles(group)}>
                  {busy === `roles-${group.group_id}` ? "Saving…" : "Save roles"}
                </button>
                <button type="button" className="t-btn t-btn--ghost t-btn--sm" disabled={busy !== null} onClick={() => handleRotateRoles(group)} title="Rotate every assigned role to the next member">
                  ⟳ Rotate roles
                </button>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
