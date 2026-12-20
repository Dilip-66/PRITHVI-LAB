import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, fireEvent, cleanup, waitFor } from "@testing-library/react";

vi.mock("@/lib/api", () => ({
  addCalorimetryObservationAuthed: vi.fn(),
  saveCalorimetryPredictionAuthed: vi.fn(),
  updateCalorimetryConfigurationAuthed: vi.fn(),
  getCalorimetryResultsAuthed: vi.fn(),
  saveExplanationAuthed: vi.fn(),
  submitGroupAttempt: vi.fn(),
  getGroupToken: vi.fn(() => "group-token"),
  ApiError: class ApiError extends Error {
    status: number;
    constructor(message: string, status: number) {
      super(message);
      this.name = "ApiError";
      this.status = status;
    }
  },
}));

vi.mock("@/features/offline/offline", () => ({
  enqueueOp: vi.fn(),
  listPendingOps: vi.fn(),
}));

import { CalorimetryWorkspace } from "./CalorimetryWorkspace";
import {
  addCalorimetryObservationAuthed,
  ApiError,
  getCalorimetryResultsAuthed,
  submitGroupAttempt,
} from "@/lib/api";
import { enqueueOp, listPendingOps } from "@/features/offline/offline";
import type { GroupAttemptView } from "@/lib/api";

const mockAddObservation = addCalorimetryObservationAuthed as ReturnType<typeof vi.fn>;
const mockResults = getCalorimetryResultsAuthed as ReturnType<typeof vi.fn>;
const mockSubmit = submitGroupAttempt as ReturnType<typeof vi.fn>;
const mockEnqueue = enqueueOp as ReturnType<typeof vi.fn>;
const mockPending = listPendingOps as ReturnType<typeof vi.fn>;

const attempt: GroupAttemptView = {
  attempt_id: "attempt-1",
  session_id: "session-1",
  group_id: "group-1",
  title: "Solution Calorimetry Investigation",
  status: "in_progress",
  revision_number: 2,
  experiment_type: "solution-calorimetry",
  configuration: { length_m: 1, gravity_m_s2: 9.81, release_angle_deg: 10 },
  calorimetry_configuration: {
    solution_mass_g: 100,
    specific_heat_capacity_j_g_k: 4.18,
    calorimeter_heat_capacity_j_k: 27.5,
    acid_concentration_mol_l: 1,
    acid_volume_ml: 50,
    base_concentration_mol_l: 1,
    base_volume_ml: 50,
    acid_mol: 0.05,
    base_mol: 0.05,
    limiting_reagent: "equal",
    moles_neutralized_mol: 0.05,
  },
  calorimetry_prediction: null,
  calorimetry_observations: [
    {
      trial_number: 1,
      initial_temperature_c: 25,
      final_temperature_c: 31,
      delta_t_c: 6,
      status: "valid",
      note: null,
      created_at: "2026-12-20T09:10:00Z",
    },
  ],
  measurement_configuration: null,
  measurement_readings: [],
  measurement_prediction: null,
  prediction: null,
  theory: null,
  simulation: null,
  trials: [],
  explanation: null,
  updated_at: "2026-12-20T10:00:00Z",
};

beforeEach(() => {
  vi.clearAllMocks();
  mockPending.mockResolvedValue([]);
  mockResults.mockRejectedValue(new ApiError("no results", 409));
  mockEnqueue.mockResolvedValue({});
});

afterEach(() => {
  cleanup();
});

function renderWorkspace(overrides: Partial<GroupAttemptView> = {}, readOnly = false) {
  const onRefresh = vi.fn();
  render(
    <CalorimetryWorkspace
      attempt={{ ...attempt, ...overrides }}
      onRefresh={onRefresh}
      readOnly={readOnly}
    />,
  );
  return { onRefresh };
}

describe("CalorimetryWorkspace", () => {
  it("shows the specification and derived limiting reagent", () => {
    renderWorkspace();

    expect(screen.getByText("Solution and calorimeter")).toBeDefined();
    expect(screen.getByText("0.0500")).toBeDefined(); // moles neutralized KPI
    expect(screen.getByText("equal")).toBeDefined(); // limiting reagent KPI
  });

  it("previews the full heat balance for entered temperatures", () => {
    renderWorkspace();

    fireEvent.change(screen.getByLabelText("Initial temperature (°C)"), { target: { value: "25" } });
    fireEvent.change(screen.getByLabelText("Final (corrected) temperature (°C)"), { target: { value: "31" } });

    expect(screen.getByText(/6\.000 K/)).toBeDefined();
    expect(screen.getByText(/2508\.0 J/)).toBeDefined();
    expect(screen.getAllByText(/-53\.46 kJ\/mol/).length).toBeGreaterThan(0);
  });

  it("validates an invalid temperature", () => {
    renderWorkspace();

    fireEvent.change(screen.getByLabelText("Initial temperature (°C)"), { target: { value: "-300" } });
    fireEvent.change(screen.getByLabelText("Final (corrected) temperature (°C)"), { target: { value: "31" } });

    expect(screen.getByRole("alert").textContent).toContain("absolute zero");
  });

  it("appends an observation and refreshes the attempt", async () => {
    mockAddObservation.mockResolvedValue({});
    const { onRefresh } = renderWorkspace();

    fireEvent.change(screen.getByLabelText("Initial temperature (°C)"), { target: { value: "25" } });
    fireEvent.change(screen.getByLabelText("Final (corrected) temperature (°C)"), { target: { value: "31" } });
    fireEvent.click(screen.getByRole("button", { name: "Append observation" }));

    await waitFor(() => expect(mockAddObservation).toHaveBeenCalledTimes(1));
    expect(mockAddObservation).toHaveBeenCalledWith(
      "attempt-1",
      {
        trial_number: 2,
        initial_temperature_c: 25,
        final_temperature_c: 31,
      },
      "group-token",
    );
    await waitFor(() => expect(onRefresh).toHaveBeenCalled());
  });

  it("queues an observation offline instead of losing it", async () => {
    mockAddObservation.mockRejectedValue(new ApiError("Network unavailable", 0));
    renderWorkspace();

    fireEvent.change(screen.getByLabelText("Initial temperature (°C)"), { target: { value: "25" } });
    fireEvent.change(screen.getByLabelText("Final (corrected) temperature (°C)"), { target: { value: "31" } });
    fireEvent.click(screen.getByRole("button", { name: "Append observation" }));

    await waitFor(() => expect(mockEnqueue).toHaveBeenCalledTimes(1));
    expect(mockEnqueue).toHaveBeenCalledWith({
      entity_type: "calorimetry_observation",
      attempt_id: "attempt-1",
      payload: {
        trial_number: 2,
        initial_temperature_c: 25,
        final_temperature_c: 31,
      },
    });
    await waitFor(() => screen.getByText(/saved on this device/));
  });

  it("summarizes repeated molar enthalpies", () => {
    renderWorkspace();

    expect(screen.getByText(/Mean ΔH -53\.46 kJ\/mol/)).toBeDefined();
  });

  it("keeps submission disabled until prediction, observation and explanation exist", () => {
    renderWorkspace();
    const button = screen.getByRole("button", { name: "Submit investigation" }) as HTMLButtonElement;
    expect(button.disabled).toBe(true);
  });

  it("submits when evidence is complete", async () => {
    mockSubmit.mockResolvedValue({});
    renderWorkspace({
      calorimetry_prediction: {
        submitted_at: "2026-12-20T09:00:00Z",
        predicted_molar_enthalpy_kj_mol: -55,
        explanation: null,
        confidence: null,
      },
      explanation: "Our mean molar enthalpy was close to the accepted neutralization value.",
    });

    const button = screen.getByRole("button", { name: "Submit investigation" }) as HTMLButtonElement;
    expect(button.disabled).toBe(false);
    fireEvent.click(button);

    await waitFor(() => expect(mockSubmit).toHaveBeenCalledWith("attempt-1"));
  });

  it("shows a locked read-only state after submission", () => {
    renderWorkspace({ status: "submitted" }, true);

    expect(screen.getByText("Submitted — evidence is locked for teacher review.")).toBeDefined();
    expect(screen.queryByRole("button", { name: "Submit investigation" })).toBeNull();
  });
});
