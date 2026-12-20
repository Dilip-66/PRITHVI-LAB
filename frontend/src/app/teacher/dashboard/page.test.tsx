import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, fireEvent, cleanup, waitFor } from "@testing-library/react";

vi.mock("@/lib/api", () => ({
  getTeacherOverview: vi.fn(),
  ApiError: class ApiError extends Error {
    status: number;
    constructor(message: string, status: number) {
      super(message);
      this.name = "ApiError";
      this.status = status;
    }
  },
}));

import TeacherDashboard from "./page";
import { getTeacherOverview, ApiError } from "@/lib/api";

const mockOverview = getTeacherOverview as ReturnType<typeof vi.fn>;

const overview = {
  teacher_name: "Dr. Rao",
  active_investigations: 3,
  total_classrooms: 2,
  total_groups: 7,
  pending_reviews: 1,
  reviewed_submissions: 4,
  completed_investigations: 5,
  recent_investigations: [
    {
      session_id: "session-1",
      title: "Pendulum Block A",
      classroom_name: "Grade 9 Physics",
      status: "active",
      access_mode: "shared_device",
      group_count: 4,
      submitted_count: 2,
      completion_percent: 50,
      pending_review_count: 1,
      updated_at: "2026-12-20T10:00:00Z",
    },
  ],
  pending_review_items: [
    {
      experiment_id: "attempt-1",
      session_id: "session-1",
      session_title: "Pendulum Block A",
      classroom_name: "Grade 9 Physics",
      group_id: "group-1",
      group_name: "Group Alpha",
      submitted_at: "2026-12-20T09:30:00Z",
      revision_number: 2,
      attempt_status: "submitted",
      latest_decision: null,
    },
  ],
};

const emptyOverview = {
  ...overview,
  active_investigations: 0,
  total_classrooms: 0,
  total_groups: 0,
  pending_reviews: 0,
  reviewed_submissions: 0,
  completed_investigations: 0,
  recent_investigations: [],
  pending_review_items: [],
};

beforeEach(() => {
  vi.clearAllMocks();
});

afterEach(() => {
  cleanup();
});

describe("TeacherDashboard", () => {
  it("shows a loading state, then renders KPI values from the API", async () => {
    mockOverview.mockResolvedValue(overview);
    render(<TeacherDashboard />);

    screen.getByText("Loading your classroom data…");

    await waitFor(() => screen.getByText("Active investigations"));

    expect(screen.getByText("Active investigations").closest("a")?.textContent).toContain("3");
    expect(screen.getByText("Classrooms").closest("a")?.textContent).toContain("2");
    expect(screen.getByText("Pending reviews").closest("a")?.textContent).toContain("1");
    expect(screen.getByText("Completed").closest("a")?.textContent).toContain("5");
    expect(mockOverview).toHaveBeenCalledTimes(1);
  });

  it("greets the teacher by first name from the API response", async () => {
    mockOverview.mockResolvedValue(overview);
    render(<TeacherDashboard />);

    await waitFor(() => screen.getByText("DR."));
  });

  it("links each recent investigation to its session page with real progress", async () => {
    mockOverview.mockResolvedValue(overview);
    render(<TeacherDashboard />);

    await waitFor(() => screen.getByText("Pendulum Block A"));

    const link = document.querySelector('a[href="/teacher/investigations/session-1"]');
    expect(link).not.toBeNull();
    expect(link?.textContent).toContain("2/4 submitted");
    expect(link?.textContent).toContain("50%");
  });

  it("links pending review items to the exact attempt review page", async () => {
    mockOverview.mockResolvedValue(overview);
    render(<TeacherDashboard />);

    await waitFor(() => screen.getByText("Group Alpha"));

    const link = document.querySelector('a[href="/teacher/reviews/attempt-1"]');
    expect(link).not.toBeNull();
  });

  it("renders empty states when there are no investigations or reviews", async () => {
    mockOverview.mockResolvedValue(emptyOverview);
    render(<TeacherDashboard />);

    await waitFor(() => screen.getByText("No investigations yet"));
    screen.getByText("Nothing awaiting review");
  });

  it("shows an error state and reloads when Try again is clicked", async () => {
    mockOverview.mockRejectedValueOnce(new ApiError("Backend unreachable.", 0));
    mockOverview.mockResolvedValueOnce(overview);

    render(<TeacherDashboard />);

    await waitFor(() => screen.getByRole("alert"));
    expect(screen.getByRole("alert").textContent).toContain("Backend unreachable.");
    expect(screen.getByText("Dashboard unavailable")).toBeDefined();

    fireEvent.click(screen.getByRole("button", { name: "Try again" }));

    await waitFor(() => screen.getByText("Active investigations"));
    expect(mockOverview).toHaveBeenCalledTimes(2);
  });
});
