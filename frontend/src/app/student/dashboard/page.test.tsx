import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, fireEvent, cleanup, waitFor } from "@testing-library/react";

const routerMock = vi.hoisted(() => ({ replace: vi.fn(), push: vi.fn() }));

vi.mock("next/navigation", () => ({
  useRouter: () => routerMock,
}));

vi.mock("@/lib/api", () => ({
  getGroupToken: vi.fn(),
  getStudentToken: vi.fn(),
  setGroupToken: vi.fn(),
  setStudentToken: vi.fn(),
  ApiError: class ApiError extends Error {
    status: number;
    constructor(message: string, status: number) {
      super(message);
      this.name = "ApiError";
      this.status = status;
    }
  },
}));

vi.mock("@/lib/auth", () => ({
  signOutStudent: vi.fn(),
}));

vi.mock("@/lib/student/student-api", () => ({
  studentDashboard: vi.fn(),
  studentProgress: vi.fn(),
  studentAssignments: vi.fn(),
}));

import StudentDashboardPage from "./page";
import {
  getGroupToken,
  getStudentToken,
  setGroupToken,
  setStudentToken,
  ApiError,
} from "@/lib/api";
import { signOutStudent } from "@/lib/auth";
import {
  studentAssignments,
  studentDashboard,
  studentProgress,
} from "@/lib/student/student-api";

const mockGroupToken = getGroupToken as ReturnType<typeof vi.fn>;
const mockStudentToken = getStudentToken as ReturnType<typeof vi.fn>;
const mockSetGroupToken = setGroupToken as ReturnType<typeof vi.fn>;
const mockSetStudentToken = setStudentToken as ReturnType<typeof vi.fn>;
const mockSignOut = signOutStudent as ReturnType<typeof vi.fn>;
const mockDashboard = studentDashboard as ReturnType<typeof vi.fn>;
const mockProgress = studentProgress as ReturnType<typeof vi.fn>;
const mockAssignments = studentAssignments as ReturnType<typeof vi.fn>;

const classroom = {
  membership_id: "membership-1",
  classroom_id: "classroom-1",
  name: "Grade 9 Physics",
  grade_level: "9",
  academic_year: "2026-27",
  joined_at: "2026-11-01T00:00:00Z",
};

const primaryExperiment = {
  id: "simple-pendulum",
  title: "Simple Pendulum",
  subject: "physics" as const,
  grade: 9,
  status: "assigned" as const,
  progress_percent: 40,
  route: "/labzones/physics/pendulum",
  session_title: "Pendulum Block A",
  classroom_name: "Grade 9 Physics",
};

const dashboard = {
  kind: "account" as const,
  student: {
    display_name: "Asha",
    class_name: "Grade 9 Physics",
    classroom_name: "Grade 9 Physics",
    classrooms: [classroom],
    joined_classrooms: 1,
    group_name: null,
    school_name: "PRITHVI LAB",
    session_title: null,
    session_status: null,
    access_mode: "account",
    members: [],
  },
  counts: { assigned: 2, in_progress: 1, completed: 1, pending_submission: 1 },
  assigned_experiments: [primaryExperiment],
  continue_learning: primaryExperiment,
  recent_activity: [
    { kind: "prediction_saved", label: "Prediction committed", at: "2026-12-19T10:00:00Z" },
  ],
};

const progress = {
  assigned_total: 2,
  completed: 1,
  in_progress: 1,
  awaiting_review: 0,
  returned: 0,
  history: [],
  revision_number: 1,
  group_name: null,
};

const assignment = {
  id: "session-1",
  title: "Pendulum Block A",
  experiment_id: "simple-pendulum",
  experiment_title: "Simple Pendulum",
  subject: "physics" as const,
  status: "in_progress" as const,
  progress_percent: 40,
  started_at: "2026-12-19T09:00:00Z",
  session_status: "active",
  access_mode: "account",
  classroom_name: "Grade 9 Physics",
  classroom_id: "classroom-1",
  attempt_id: "attempt-9",
  attempt_status: "in_progress",
};

beforeEach(() => {
  vi.clearAllMocks();
  routerMock.replace.mockClear();
  mockGroupToken.mockReturnValue("");
  mockStudentToken.mockReturnValue("student-token");
  mockDashboard.mockResolvedValue(dashboard);
  mockProgress.mockResolvedValue(progress);
  mockAssignments.mockResolvedValue([assignment]);
});

afterEach(() => {
  cleanup();
});

describe("StudentDashboardPage", () => {
  it("redirects to the student login when no pass or account token exists", async () => {
    mockStudentToken.mockReturnValue("");
    render(<StudentDashboardPage />);

    await waitFor(() =>
      expect(routerMock.replace).toHaveBeenCalledWith("/student/login"),
    );
    expect(mockDashboard).not.toHaveBeenCalled();
  });

  it("renders the signed-in student's name and real counts from the API", async () => {
    render(<StudentDashboardPage />);

    screen.getByText("Opening your laboratory…");

    await waitFor(() => screen.getByText("ASHA"));

    expect(screen.getByText("Assigned").closest("a")?.textContent).toContain("2");
    expect(screen.getByText("In progress").closest("a")?.textContent).toContain("1");
    expect(screen.getByText("Completed").closest("a")?.textContent).toContain("1");
    expect(screen.getByText("Pending submission").closest("a")?.textContent).toContain("1");
  });

  it("lists only the classrooms returned for this student", async () => {
    render(<StudentDashboardPage />);

    await waitFor(() => screen.getByText("Grade 9 Physics"));
    expect(screen.queryByText("Grade 10 Chemistry")).toBeNull();
  });

  it("renders the recent activity table from the API", async () => {
    render(<StudentDashboardPage />);

    await waitFor(() => screen.getByText("Prediction committed"));
    expect(screen.getByText("Recent activity")).toBeDefined();
  });

  it("shows the continue-learning card for the assigned investigation", async () => {
    render(<StudentDashboardPage />);

    await waitFor(() => screen.getByText("Simple Pendulum"));
    expect(screen.getByText("Continue learning")).toBeDefined();
    expect(screen.getByText("40%")).toBeDefined();
    // Account students have no attempt yet; they enter through the join flow.
    expect(screen.getByRole("link", { name: /Enter the investigation/ }).getAttribute("href")).toBe("/join");
  });

  it("shows empty states when nothing is assigned", async () => {
    mockDashboard.mockResolvedValue({
      ...dashboard,
      counts: { assigned: 0, in_progress: 0, completed: 0, pending_submission: 0 },
      assigned_experiments: [],
      continue_learning: null,
      recent_activity: [],
    });
    mockAssignments.mockResolvedValue([]);

    render(<StudentDashboardPage />);

    await waitFor(() => screen.getByText("Nothing assigned yet"));
    screen.getByText("No activity yet");
  });

  it("shows an error state and retries the load", async () => {
    mockDashboard.mockRejectedValueOnce(new ApiError("Student API down.", 502));
    render(<StudentDashboardPage />);

    await waitFor(() => screen.getByRole("alert"));
    expect(screen.getByText("Your lab is unreachable")).toBeDefined();
    expect(screen.getByRole("alert").textContent).toContain("Student API down.");

    fireEvent.click(screen.getByRole("button", { name: "Try again" }));

    await waitFor(() => screen.getByText("ASHA"));
  });

  it("clears both passes and signs out when the student leaves", async () => {
    mockSignOut.mockResolvedValue(undefined);
    render(<StudentDashboardPage />);

    await waitFor(() => screen.getByRole("button", { name: "Sign out" }));
    fireEvent.click(screen.getByRole("button", { name: "Sign out" }));

    expect(mockSetGroupToken).toHaveBeenCalledWith("");
    expect(mockSetStudentToken).toHaveBeenCalledWith("");
    expect(mockSignOut).toHaveBeenCalledTimes(1);
    expect(routerMock.replace).toHaveBeenCalledWith("/student/login");
  });
});
