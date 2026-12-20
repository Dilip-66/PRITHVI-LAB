import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, fireEvent, cleanup, waitFor } from "@testing-library/react";

const routerMock = vi.hoisted(() => ({ push: vi.fn(), replace: vi.fn() }));

vi.mock("next/navigation", () => ({
  useRouter: () => routerMock,
  useSearchParams: () => ({ get: () => null }),
}));

vi.mock("@/lib/api", () => ({
  listClassrooms: vi.fn(),
  listInvestigationSessions: vi.fn(),
  createInvestigationSession: vi.fn(),
  ApiError: class ApiError extends Error {
    status: number;
    constructor(message: string, status: number) {
      super(message);
      this.name = "ApiError";
      this.status = status;
    }
  },
}));

import NewInvestigationPage from "./page";
import {
  createInvestigationSession,
  listClassrooms,
  listInvestigationSessions,
} from "@/lib/api";

const mockClassrooms = listClassrooms as ReturnType<typeof vi.fn>;
const mockSessions = listInvestigationSessions as ReturnType<typeof vi.fn>;
const mockCreate = createInvestigationSession as ReturnType<typeof vi.fn>;

const classroom = {
  classroom_id: "classroom-1",
  name: "Grade 9 Physics",
  grade_level: "9",
  academic_year: "2026-27",
  status: "active",
  created_at: "2026-11-01T00:00:00Z",
  updated_at: "2026-11-01T00:00:00Z",
  session_count: 2,
  group_count: 4,
  active_group_count: 3,
};

beforeEach(() => {
  vi.clearAllMocks();
  routerMock.push.mockClear();
  mockClassrooms.mockResolvedValue([classroom]);
  mockSessions.mockResolvedValue([]);
  mockCreate.mockResolvedValue({ session_id: "session-9" });
});

afterEach(() => {
  cleanup();
});

function next() {
  fireEvent.click(screen.getByRole("button", { name: /Continue/ }));
}

async function reachExperimentStep() {
  render(<NewInvestigationPage />);
  await waitFor(() => screen.getByText("Grade 9 Physics"));
  fireEvent.click(screen.getByText("Grade 9 Physics"));
  next();
  await waitFor(() => screen.getByText("Choose the experiment"));
}

describe("New investigation wizard", () => {
  it("offers the pendulum, Vernier caliper and micrometer", async () => {
    await reachExperimentStep();

    expect(screen.getAllByText("Simple Pendulum").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Vernier Caliper").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Micrometer Screw Gauge").length).toBeGreaterThan(0);
  });

  it("creates a micrometer investigation with the selected experiment key", async () => {
    await reachExperimentStep();

    fireEvent.click(screen.getByText("Micrometer Screw Gauge"));
    next(); // groups
    next(); // setup
    next(); // review
    next(); // create

    await waitFor(() => screen.getByRole("button", { name: "Create investigation" }));
    fireEvent.click(screen.getByRole("button", { name: "Create investigation" }));

    await waitFor(() => expect(mockCreate).toHaveBeenCalledTimes(1));
    expect(mockCreate).toHaveBeenCalledWith(
      expect.objectContaining({
        classroom_id: "classroom-1",
        experiment_key: "micrometer",
        experiment_version: "1.0.0",
      }),
    );
    await waitFor(() => expect(routerMock.push).toHaveBeenCalledWith("/teacher/investigations/session-9"));
  });

  it("defaults to the simple pendulum", async () => {
    await reachExperimentStep();
    next();
    next();
    next();
    next();

    await waitFor(() => screen.getByRole("button", { name: "Create investigation" }));
    fireEvent.click(screen.getByRole("button", { name: "Create investigation" }));

    await waitFor(() => expect(mockCreate).toHaveBeenCalledTimes(1));
    expect(mockCreate).toHaveBeenCalledWith(
      expect.objectContaining({ experiment_key: "simple-pendulum" }),
    );
  });
});
