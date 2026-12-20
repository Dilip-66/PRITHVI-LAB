import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, fireEvent, cleanup, act } from "@testing-library/react";
import { TeacherAuthForm } from "./TeacherAuthForm";

const mockReplace = vi.hoisted(() => vi.fn());
const mockPush = vi.hoisted(() => vi.fn());

vi.mock("next/navigation", () => ({
  useRouter: () => ({ replace: mockReplace, push: mockPush }),
  useSearchParams: () => ({ get: vi.fn(() => null) }),
  usePathname: () => "/teacher/signup",
}));

vi.mock("@/lib/auth", () => ({
  isSupabaseConfigured: true,
  signUpWithPassword: vi.fn(),
  signInWithPassword: vi.fn(),
  syncTeacherProfile: vi.fn(),
  getStoredInvitationToken: vi.fn(() => null),
  setStoredInvitationToken: vi.fn(),
  sendPasswordReset: vi.fn(),
}));

vi.mock("@/lib/api", () => ({
  setToken: vi.fn(),
  API_URL: "http://127.0.0.1:8000",
}));

import {
  signUpWithPassword,
  syncTeacherProfile,
  setStoredInvitationToken,
  getStoredInvitationToken,
} from "@/lib/auth";
import { setToken } from "@/lib/api";

const mockSignUp = signUpWithPassword as ReturnType<typeof vi.fn>;
const mockSync = syncTeacherProfile as ReturnType<typeof vi.fn>;
const mockSetStored = setStoredInvitationToken as ReturnType<typeof vi.fn>;
const mockGetStored = getStoredInvitationToken as ReturnType<typeof vi.fn>;
const mockSetToken = setToken as ReturnType<typeof vi.fn>;

const baseSignup = {
  "Display name": "Dr. Rao",
  Email: "rao@school.org",
  Password: "password123",
  "Confirm password": "password123",
  "Invitation token": "inv-token-123",
};

function fillSignup(values = baseSignup) {
  for (const [label, value] of Object.entries(values)) {
    const input = screen.getByLabelText(label) as HTMLInputElement;
    fireEvent.change(input, { target: { value } });
  }
}

function submit() {
  fireEvent.submit(screen.getByRole("button", { name: /Create account/ }));
}

beforeEach(() => {
  vi.clearAllMocks();
  mockReplace.mockClear();
  mockSignUp.mockResolvedValue({ accessToken: "supabase-token-1" });
  mockSync.mockResolvedValue({
    actor_id: "actor-1",
    display_name: "Dr. Rao",
    actor_type: "teacher",
    is_new: true,
  });
  mockGetStored.mockReturnValue(null);
});

afterEach(() => {
  cleanup();
});

describe("TeacherAuthForm (signup)", () => {
  it("renders all required registration fields", () => {
    render(<TeacherAuthForm mode="signup" />);

    // getBy* throws if the element is absent, so these assert presence.
    screen.getByLabelText("Display name");
    screen.getByLabelText("Email");
    screen.getByLabelText("Password");
    screen.getByLabelText("Confirm password");
    screen.getByLabelText("Invitation token");
  });

  it("shows a useful error when the invitation token is missing", () => {
    render(<TeacherAuthForm mode="signup" />);
    fillSignup({ ...baseSignup, "Invitation token": "" });
    submit();

    const alert = screen.getByRole("alert");
    expect(alert.textContent).toContain("invitation token");
    expect(mockSignUp).not.toHaveBeenCalled();
    expect(mockReplace).not.toHaveBeenCalled();
  });

  it("rejects submission with an invalid email", () => {
    render(<TeacherAuthForm mode="signup" />);
    fillSignup({ ...baseSignup, Email: "not-an-email" });
    submit();

    expect(screen.getByRole("alert").textContent).toContain("valid email");
    expect(mockSignUp).not.toHaveBeenCalled();
    expect(mockReplace).not.toHaveBeenCalled();
  });

  it("does not redirect before Supabase sign-up succeeds", async () => {
    mockSignUp.mockRejectedValue(new Error("Email already in use."));
    render(<TeacherAuthForm mode="signup" />);
    fillSignup();
    submit();

    await new Promise((resolve) => setTimeout(resolve, 0));

    expect(screen.getByRole("alert").textContent).toContain("Email already in use.");
    expect(mockReplace).not.toHaveBeenCalled();
  });

  it("shows a loading state while submitting", async () => {
    let resolveSync: ((value: unknown) => void) | null = null;
    mockSync.mockImplementation(() => new Promise((resolve) => (resolveSync = resolve)));
    render(<TeacherAuthForm mode="signup" />);
    fillSignup();
    submit();

    // Wait for Supabase sign-up to resolve so syncTeacherProfile is invoked.
    await new Promise((resolve) => setTimeout(resolve, 0));

    const button = screen.getByRole("button", { name: /Creating/ }) as HTMLButtonElement;
    expect(button.disabled).toBe(true);

    await act(async () => {
      resolveSync!(undefined);
    });

    expect(button.disabled).toBe(false);
  });

  it("calls signUpWithPassword, syncTeacherProfile with the invitation token, and redirects on success", async () => {
    render(<TeacherAuthForm mode="signup" />);
    fillSignup();
    submit();

    await new Promise((resolve) => setTimeout(resolve, 0));

    expect(mockSignUp).toHaveBeenCalledWith("rao@school.org", "password123", "Dr. Rao");
    expect(mockSetStored).toHaveBeenCalledWith("inv-token-123");
    expect(mockSetToken).toHaveBeenCalledWith("supabase-token-1");
    expect(mockSync).toHaveBeenCalledWith("Dr. Rao", "inv-token-123");
    expect(mockReplace).toHaveBeenCalledWith("/teacher/dashboard");
    expect(mockSetStored).toHaveBeenCalledWith("");
  });

  it("stores the invitation token but does not redirect when email confirmation is required", async () => {
    mockSignUp.mockResolvedValue({ accessToken: null });
    render(<TeacherAuthForm mode="signup" />);
    fillSignup();
    submit();

    await new Promise((resolve) => setTimeout(resolve, 0));

    expect(mockSetStored).toHaveBeenCalledWith("inv-token-123");
    expect(mockReplace).not.toHaveBeenCalled();
    // A confirmation notice is rendered.
    screen.getByRole("status");
  });
});
