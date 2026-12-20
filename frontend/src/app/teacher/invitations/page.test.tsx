import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, fireEvent, cleanup } from "@testing-library/react";
import TeacherInvitationsPage from "./page";

const mockPush = vi.hoisted(() => vi.fn());

vi.mock("next/navigation", () => ({
  useRouter: () => ({ replace: vi.fn(), push: mockPush }),
  useSearchParams: () => ({ get: vi.fn(() => null) }),
  usePathname: () => "/teacher/invitations",
}));

vi.mock("@/lib/api", () => ({
  createTeacherInvitation: vi.fn(),
  listTeacherInvitations: vi.fn(),
  ApiError: class ApiError extends Error {
    constructor(message: string, public status: number) {
      super(message);
      this.name = "ApiError";
      this.status = status;
    }
  },
}));

import { createTeacherInvitation, listTeacherInvitations } from "@/lib/api";
import { ApiError } from "@/lib/api";

const mockCreateInvitation = createTeacherInvitation as ReturnType<typeof vi.fn>;
const mockListInvitations = listTeacherInvitations as ReturnType<typeof vi.fn>;

beforeEach(() => {
  vi.clearAllMocks();
  mockPush.mockClear();
  mockListInvitations.mockResolvedValue([]);
});

afterEach(() => {
  cleanup();
});

function fillEmail(value: string) {
  const input = screen.getByLabelText("Invitee email") as HTMLInputElement;
  fireEvent.change(input, { target: { value } });
}

function submit() {
  fireEvent.submit(screen.getByRole("button", { name: /Create invitation/ }));
}

describe("TeacherInvitationsPage", () => {
  it("renders the invitation form", () => {
    render(<TeacherInvitationsPage />);

    screen.getByLabelText("Invitee email");
    screen.getByRole("button", { name: /Create invitation/ });
  });

  it("explains that the invitee must use the same email", () => {
    render(<TeacherInvitationsPage />);

    expect(
      screen.getByText(/The invitation is bound to this email address/)
    ).toBeDefined();
  });

  it("rejects invalid email before calling the API", () => {
    render(<TeacherInvitationsPage />);
    fillEmail("not-an-email");
    submit();

    expect(screen.getByRole("alert").textContent).toContain("valid email address");
    expect(mockCreateInvitation).not.toHaveBeenCalled();
  });

  it("shows a loading state while creating", async () => {
    let resolveCreate: ((value: unknown) => void) | null = null;
    mockCreateInvitation.mockImplementation(
      () => new Promise((resolve) => (resolveCreate = resolve))
    );

    render(<TeacherInvitationsPage />);
    fillEmail("colleague@school.org");
    submit();

    const button = screen.getByRole("button", { name: /Creating/ }) as HTMLButtonElement;
    expect(button.disabled).toBe(true);

    // Resolve the promise to clear loading state.
    await new Promise((r) => setTimeout(r, 0));
    resolveCreate!(undefined);
    await new Promise((r) => setTimeout(r, 0));

    expect(button.disabled).toBe(false);
  });

  it("displays the invitation token on success", async () => {
    mockCreateInvitation.mockResolvedValue({
      invitation_id: "inv-1",
      email: "colleague@school.org",
      token: "abc123token",
      expires_at: "2026-12-27T12:00:00Z",
    });

    render(<TeacherInvitationsPage />);
    fillEmail("colleague@school.org");
    submit();

    await new Promise((r) => setTimeout(r, 0));

    expect(mockCreateInvitation).toHaveBeenCalledWith("colleague@school.org");
    expect(screen.getByText("Invitation created")).toBeDefined();
    expect(screen.getByText(/abc123token/)).toBeDefined();
    expect(screen.getByText(/colleague@school\.org/)).toBeDefined();
  });

  it("shows an error when invitation creation fails", async () => {
    mockCreateInvitation.mockRejectedValue(
      new ApiError("An active invitation already exists for this email address.", 409)
    );

    render(<TeacherInvitationsPage />);
    fillEmail("colleague@school.org");
    submit();

    await new Promise((r) => setTimeout(r, 0));

    expect(screen.getByRole("alert").textContent).toContain(
      "An active invitation already exists for this email address."
    );
    expect(screen.queryByText("Invitation created")).toBeNull();
  });

  it("copies the token to clipboard", async () => {
    const copySpy = vi.spyOn(navigator.clipboard, "writeText").mockResolvedValue(undefined);

    mockCreateInvitation.mockResolvedValue({
      invitation_id: "inv-1",
      email: "colleague@school.org",
      token: "copy-me-token",
      expires_at: "2026-12-27T12:00:00Z",
    });

    render(<TeacherInvitationsPage />);
    fillEmail("colleague@school.org");
    submit();

    await new Promise((r) => setTimeout(r, 0));

    const copyButton = screen.getByRole("button", { name: /Copy/ });
    fireEvent.click(copyButton);

    await new Promise((r) => setTimeout(r, 0));

    expect(copySpy).toHaveBeenCalledWith("copy-me-token");
    copySpy.mockRestore();
  });
});
