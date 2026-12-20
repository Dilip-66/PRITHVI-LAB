import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, fireEvent, cleanup } from "@testing-library/react";
import { TeacherLoginForm } from "./TeacherLoginForm";

const mockReplace = vi.hoisted(() => vi.fn());
const mockPush = vi.hoisted(() => vi.fn());

vi.mock("next/navigation", () => ({
  useRouter: () => ({ replace: mockReplace, push: mockPush }),
  useSearchParams: () => ({ get: vi.fn(() => null) }),
  usePathname: () => "/login",
}));

vi.mock("@/lib/auth", () => ({
  isSupabaseConfigured: true,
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
  signInWithPassword,
  syncTeacherProfile,
  setStoredInvitationToken,
  getStoredInvitationToken,
} from "@/lib/auth";
import { setToken } from "@/lib/api";

const mockSignIn = signInWithPassword as ReturnType<typeof vi.fn>;
const mockSync = syncTeacherProfile as ReturnType<typeof vi.fn>;
const mockSetStored = setStoredInvitationToken as ReturnType<typeof vi.fn>;
const mockGetStored = getStoredInvitationToken as ReturnType<typeof vi.fn>;
const mockSetToken = setToken as ReturnType<typeof vi.fn>;

const baseLogin = { Email: "rao@school.org", Password: "password123" };

function fillLogin(values = baseLogin) {
  for (const [label, value] of Object.entries(values)) {
    const input = screen.getByLabelText(label) as HTMLInputElement;
    fireEvent.change(input, { target: { value } });
  }
}

function submit() {
  fireEvent.submit(screen.getByRole("button", { name: /Sign in to the lab/ }));
}

beforeEach(() => {
  vi.clearAllMocks();
  mockReplace.mockClear();
  mockSignIn.mockResolvedValue({ accessToken: "supabase-token-1" });
  mockSync.mockResolvedValue({
    actor_id: "actor-1",
    display_name: "Dr. Rao",
    actor_type: "teacher",
    is_new: false,
  });
  mockGetStored.mockReturnValue(null);
});

afterEach(() => {
  cleanup();
});

describe("TeacherLoginForm", () => {
  it("provides a Create New Account button that navigates to teacher registration", () => {
    render(<TeacherLoginForm />);

    const button = screen.getByRole("button", { name: /Create a teacher account/ });
    expect(button.getAttribute("type")).toBe("button");
    fireEvent.click(button);
    expect(mockPush).toHaveBeenCalledWith("/teacher/signup");
  });

  it("does not redirect before authentication and teacher sync succeed", async () => {
    mockSignIn.mockRejectedValue(new Error("Invalid email or password."));
    render(<TeacherLoginForm />);
    fillLogin();
    submit();

    await new Promise((resolve) => setTimeout(resolve, 0));

    expect(screen.getByRole("alert").textContent).toContain("Invalid email or password.");
    expect(mockReplace).not.toHaveBeenCalled();
  });

  it("rejects missing email and password", () => {
    render(<TeacherLoginForm />);
    fillLogin({ Email: "", Password: "" });
    submit();

    expect(screen.getByRole("alert").textContent).toContain("valid email address");
    expect(mockSignIn).not.toHaveBeenCalled();
    expect(mockReplace).not.toHaveBeenCalled();
  });

  it("does not produce a false success when backend synchronization fails", async () => {
    mockSignIn.mockResolvedValue({ accessToken: "supabase-token-1" });
    mockSync.mockRejectedValue(new Error("Backend synchronization failed."));
    render(<TeacherLoginForm />);
    fillLogin();
    submit();

    await new Promise((resolve) => setTimeout(resolve, 0));

    expect(screen.getByRole("alert").textContent).toContain("Backend synchronization failed.");
    // No redirect: no false login success even though a token was obtained.
    expect(mockReplace).not.toHaveBeenCalled();
  });

  it("authenticates, syncs the teacher profile, and opens /teacher/dashboard on success", async () => {
    mockGetStored.mockReturnValue("stored-invitation-token");
    render(<TeacherLoginForm />);
    fillLogin();
    submit();

    await new Promise((resolve) => setTimeout(resolve, 0));

    expect(mockSignIn).toHaveBeenCalledWith("rao@school.org", "password123");
    expect(mockSetToken).toHaveBeenCalledWith("supabase-token-1");
    expect(mockSync).toHaveBeenCalledWith(undefined, "stored-invitation-token");
    expect(mockReplace).toHaveBeenCalledWith("/teacher/dashboard");
    expect(mockSetStored).toHaveBeenCalledWith("");
  });
});
