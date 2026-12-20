/**
 * PRITHVI LAB authentication.
 *
 * Primary path: Supabase email/password sign-in (requires
 * NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY).
 * The resulting access token is verified server-side on every API call.
 *
 * Development fallback: when Supabase is not configured, the backend's
 * development-only token path is used. The login form asks for the dev
 * access token instead of an email/password, and the backend verifies it
 * exactly like a real bearer token. This is not a fake login — every
 * backend permission checks still runs.
 */

import { createClient, type SupabaseClient } from "@supabase/supabase-js";
import { API_URL, getToken } from "@/lib/api";

const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL ?? "";
const supabaseAnonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY ?? "";
const teacherSupabaseStorageKey = "prithvix-teacher-session";

let client: SupabaseClient | null = null;

export function getSupabase(): SupabaseClient | null {
  if (!supabaseUrl || !supabaseAnonKey) return null;
  if (!client) {
    client = createClient(supabaseUrl, supabaseAnonKey, {
      auth: {
        persistSession: true,
        autoRefreshToken: true,
        storageKey: teacherSupabaseStorageKey,
      },
    });
  }
  return client;
}

export const isSupabaseConfigured = Boolean(supabaseUrl && supabaseAnonKey);

/**
 * Recover the persisted Supabase access token when a new tab has no
 * sessionStorage API token yet. The backend still validates this token before
 * granting any application access.
 */
export function getPersistedTeacherAccessToken(): string | null {
  if (typeof window === "undefined") return null;

  try {
    const raw = window.localStorage.getItem(teacherSupabaseStorageKey);
    if (!raw) return null;
    const session = JSON.parse(raw) as { access_token?: unknown };
    return typeof session.access_token === "string" && session.access_token
      ? session.access_token
      : null;
  } catch {
    return null;
  }
}

export interface SignInResult {
  accessToken: string;
}

interface TeacherSignUpResult {
  accessToken: string | null;
}

export async function signUpWithPassword(
  email: string,
  password: string,
  displayName: string,
): Promise<TeacherSignUpResult> {
  const supabase = getSupabase();
  if (!supabase) {
    throw new Error(
      "Supabase is not configured for this deployment. Use the development access token instead.",
    );
  }

  const { data, error } = await supabase.auth.signUp({
    email: email.trim(),
    password,
    options: {
      data: { display_name: displayName.trim() },
    },
  });

  if (error) {
    throw new Error(error.message);
  }

  const token = data.session?.access_token ?? null;
  return { accessToken: token };
}

export async function signInWithPassword(
  email: string,
  password: string,
): Promise<SignInResult> {
  const supabase = getSupabase();
  if (!supabase) {
    throw new Error(
      "Supabase is not configured for this deployment. Use the development access token instead.",
    );
  }

  const { data, error } = await supabase.auth.signInWithPassword({
    email: email.trim(),
    password,
  });

  if (error || !data.session?.access_token) {
    throw new Error(
      error?.message === "Invalid login credentials"
        ? "Invalid email or password."
        : error?.message ?? "Sign-in failed. Please try again.",
    );
  }

  return { accessToken: data.session.access_token };
}

export async function syncTeacherProfile(
  displayName?: string,
  invitationToken?: string,
): Promise<{ actor_id: string; display_name: string; actor_type: string; is_new: boolean }> {
  const token = getToken();
  if (!token) {
    throw new Error("No authentication token available.");
  }

  const body: Record<string, unknown> = {};
  if (displayName) body.display_name = displayName;
  if (invitationToken) body.invitation_token = invitationToken;

  let response: Response;
  try {
    response = await fetch(`${API_URL}/api/v1/teacher/auth/sync`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify(body),
    });
  } catch {
    throw new Error(
      `Backend unreachable at ${API_URL}. Start the API and try again.`,
    );
  }

  if (!response.ok) {
    const text = await response.text().catch(() => "");
    throw new Error(
      text || `Teacher profile sync failed with status ${response.status}.`,
    );
  }

  return response.json();
}

/** Verify a pasted development access token against the real backend. */
export async function verifyDevToken(token: string): Promise<SignInResult> {
  const trimmed = token.trim();
  if (!trimmed) {
    throw new Error("Enter the development access token.");
  }

  let response: Response;
  try {
    response = await fetch(`${API_URL}/api/v1/auth/me`, {
      headers: { Authorization: `Bearer ${trimmed}` },
    });
  } catch {
    throw new Error(
      `Backend unreachable at ${API_URL}. Start the API and try again.`,
    );
  }

  if (!response.ok) {
    throw new Error(
      "That token is not accepted by the backend. Check the token and try again.",
    );
  }

  const me = (await response.json()) as { actor_type?: string };
  if (me.actor_type !== "teacher") {
    throw new Error("That token belongs to a non-teacher account.");
  }

  return { accessToken: trimmed };
}

const studentSupabaseKey = "prithvix-student-session";
const teacherInviteTokenKey = "prithvix_teacher_invite_token";
let studentClient: SupabaseClient | null = null;

export function getStoredInvitationToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(teacherInviteTokenKey) ?? null;
}

export function setStoredInvitationToken(token: string): void {
  if (typeof window === "undefined") return;
  if (token.trim()) {
    window.localStorage.setItem(teacherInviteTokenKey, token.trim());
  } else {
    window.localStorage.removeItem(teacherInviteTokenKey);
  }
}

export function getStudentSupabase(): SupabaseClient | null {
  if (!supabaseUrl || !supabaseAnonKey) return null;
  if (!studentClient) {
    studentClient = createClient(supabaseUrl, supabaseAnonKey, {
      auth: {
        persistSession: true,
        autoRefreshToken: true,
        storageKey: studentSupabaseKey,
      },
    });
  }
  return studentClient;
}

export interface StudentSignUpResult {
  accessToken: string | null;
  needsEmailConfirmation: boolean;
}

export async function signUpStudentWithPassword(
  email: string,
  password: string,
  displayName: string,
): Promise<StudentSignUpResult> {
  const supabase = getStudentSupabase();
  if (!supabase) {
    throw new Error("Student sign-up is not configured for this deployment.");
  }

  const { data, error } = await supabase.auth.signUp({
    email: email.trim(),
    password,
    options: {
      data: { display_name: displayName.trim() },
    },
  });

  if (error) {
    throw new Error(error.message);
  }

  const token = data.session?.access_token ?? null;
  return { accessToken: token, needsEmailConfirmation: token === null };
}

export async function signInStudentWithPassword(
  email: string,
  password: string,
): Promise<SignInResult> {
  const supabase = getStudentSupabase();
  if (!supabase) {
    throw new Error("Student sign-in is not configured for this deployment.");
  }

  const { data, error } = await supabase.auth.signInWithPassword({
    email: email.trim(),
    password,
  });

  if (error || !data.session?.access_token) {
    throw new Error(
      error?.message === "Invalid login credentials"
        ? "Invalid email or password."
        : error?.message ?? "Sign-in failed. Please try again.",
    );
  }

  return { accessToken: data.session.access_token };
}

export async function signOutStudent(): Promise<void> {
  const supabase = getStudentSupabase();
  if (supabase) {
    try {
      await supabase.auth.signOut();
    } catch {
      // Local session is cleared regardless.
    }
  }
}

export async function sendPasswordReset(email: string): Promise<void> {
  const supabase = getSupabase();
  if (!supabase) {
    throw new Error("Password reset is available when Supabase is configured.");
  }

  const { error } = await supabase.auth.resetPasswordForEmail(email.trim(), {
    redirectTo:
      typeof window !== "undefined"
        ? `${window.location.origin}/login`
        : undefined,
  });

  if (error) {
    throw new Error(error.message);
  }
}

export async function signOutEverywhere(): Promise<void> {
  const supabase = getSupabase();
  if (supabase) {
    try {
      await supabase.auth.signOut();
    } catch {
      // Local session is cleared regardless.
    }
  }
}
