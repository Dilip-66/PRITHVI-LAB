import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, fireEvent, cleanup, waitFor } from "@testing-library/react";

vi.mock("@/lib/api", () => ({
  addMeasurementReadingAuthed: vi.fn(),
  saveMeasurementPredictionAuthed: vi.fn(),
  updateMeasurementConfigurationAuthed: vi.fn(),
  getMeasurementResultsAuthed: vi.fn(),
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

import { MeasurementWorkspace } from "./MeasurementWorkspace";
import {
  addMeasurementReadingAuthed,
  ApiError,
  getMeasurementResultsAuthed,
  submitGroupAttempt,
} from "@/lib/api";
import { enqueueOp, listPendingOps } from "@/features/offline/offline";
import type { GroupAttemptView } from "@/lib/api";

const mockAddReading = addMeasurementReadingAuthed as ReturnType<typeof vi.fn>;
const mockResults = getMeasurementResultsAuthed as ReturnType<typeof vi.fn>;
const mockSubmit = submitGroupAttempt as ReturnType<typeof vi.fn>;
const mockEnqueue = enqueueOp as ReturnType<typeof vi.fn>;
const mockPending = listPendingOps as ReturnType<typeof vi.fn>;

const attempt: GroupAttemptView = {
  attempt_id: "attempt-1",
  session_id: "session-1",
  group_id: "group-1",
  title: "Vernier Investigation",
  status: "in_progress",
  revision_number: 1,
  experiment_type: "vernier-caliper",
  configuration: { length_m: 1, gravity_m_s2: 9.81, release_angle_deg: 10 },
  measurement_configuration: {
    instrument: "vernier_caliper",
    unit: "mm",
    zero_error_mm: 0.04,
    zero_correction_mm: -0.04,
    least_count_mm: 0.02,
    main_scale_division_mm: 1,
    vernier_divisions: 50,
    pitch_mm: 0.5,
    thimble_divisions: 50,
    max_range_mm: null,
  },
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
    <MeasurementWorkspace
      attempt={{ ...attempt, ...overrides }}
      onRefresh={onRefresh}
      readOnly={readOnly}
    />,
  );
  return { onRefresh };
}

describe("MeasurementWorkspace", () => {
  it("shows the instrument specification and derived least count", () => {
    renderWorkspace();

    expect(screen.getByText("Vernier caliper")).toBeDefined();
    expect(screen.getByText("0.020")).toBeDefined(); // least count KPI
    expect(screen.getByText("0.04")).toBeDefined(); // zero error KPI
    expect(screen.getByText("-0.04")).toBeDefined(); // zero correction KPI
  });

  it("previews observed and corrected readings for entered raw values", () => {
    renderWorkspace();

    fireEvent.change(screen.getByLabelText("Main scale reading (mm)"), { target: { value: "24" } });
    fireEvent.change(screen.getByLabelText("Coinciding vernier division"), { target: { value: "43" } });

    expect(screen.getByText(/24\.860 mm/)).toBeDefined();
    expect(screen.getByText(/24\.820 mm/)).toBeDefined();
  });

  it("validates an out-of-range scale division", () => {
    renderWorkspace();

    fireEvent.change(screen.getByLabelText("Main scale reading (mm)"), { target: { value: "24" } });
    fireEvent.change(screen.getByLabelText("Coinciding vernier division"), { target: { value: "50" } });

    expect(screen.getByRole("alert").textContent).toContain("between 0 and 49");
  });

  it("appends a reading online and refreshes the attempt", async () => {
    mockAddReading.mockResolvedValue({});
    const { onRefresh } = renderWorkspace();

    fireEvent.change(screen.getByLabelText("Main scale reading (mm)"), { target: { value: "24" } });
    fireEvent.change(screen.getByLabelText("Coinciding vernier division"), { target: { value: "43" } });
    fireEvent.click(screen.getByRole("button", { name: "Append reading" }));

    await waitFor(() => expect(mockAddReading).toHaveBeenCalledTimes(1));
    expect(mockAddReading).toHaveBeenCalledWith(
      "attempt-1",
      { trial_number: 1, main_scale_reading_mm: 24, scale_division: 43 },
      "group-token",
    );
    await waitFor(() => expect(onRefresh).toHaveBeenCalled());
  });

  it("queues a reading offline instead of losing it", async () => {
    mockAddReading.mockRejectedValue(new ApiError("Network unavailable", 0));
    renderWorkspace();

    fireEvent.change(screen.getByLabelText("Main scale reading (mm)"), { target: { value: "24" } });
    fireEvent.change(screen.getByLabelText("Coinciding vernier division"), { target: { value: "43" } });
    fireEvent.click(screen.getByRole("button", { name: "Append reading" }));

    await waitFor(() => expect(mockEnqueue).toHaveBeenCalledTimes(1));
    expect(mockEnqueue).toHaveBeenCalledWith({
      entity_type: "measurement_reading",
      attempt_id: "attempt-1",
      payload: { trial_number: 1, main_scale_reading_mm: 24, scale_division: 43 },
    });
    await waitFor(() => screen.getByText(/saved on this device/));
  });

  it("keeps submission disabled until prediction, reading and explanation exist", () => {
    renderWorkspace();
    const button = screen.getByRole("button", { name: "Submit investigation" }) as HTMLButtonElement;
    expect(button.disabled).toBe(true);
  });

  it("submits when evidence is complete", async () => {
    mockSubmit.mockResolvedValue({});
    renderWorkspace({
      measurement_prediction: { submitted_at: "2026-12-20T09:00:00Z", predicted_value_mm: 20, explanation: null, confidence: null },
      measurement_readings: [
        { trial_number: 1, main_scale_reading_mm: 20, scale_division: 1, observed_mm: 20.02, zero_error_mm: 0, corrected_mm: 20.02, status: "valid", note: null, created_at: "2026-12-20T09:10:00Z" },
      ],
      explanation: "Our mean corrected reading was 20.02 mm; the spread is one least count.",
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
