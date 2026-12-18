import {
  API_URL,
  ApiError,
  getGroupToken,
  getStudentToken,
  request,
  studentAuthorizeGroup,
  studentJoin,
  setGroupToken,
  setStudentToken,
  type GroupAccessView,
} from "@/lib/api";
import type {
  StudentAssignment,
  StudentClassroom,
  StudentContext,
  StudentDashboard,
  StudentExperiment,
  StudentProgress,
  StudentResource,
} from "./student-types";

// Group pass wins when present (an investigation group context);
// the account session is the standing identity otherwise.
const pass = () => getGroupToken() || getStudentToken();

function authed<T>(method: string, path: string, body?: unknown): Promise<T> {
  return request<T>(method, path, body, { tokenOverride: pass() });
}

export { ApiError };
export { studentAuthorizeGroup, studentJoin, setGroupToken, setStudentToken, getStudentToken };

export async function joinStudentSession(sessionCode: string, groupCode: string): Promise<GroupAccessView> {
  const joined = await studentJoin(sessionCode);
  void joined;
  return studentAuthorizeGroup(sessionCode, groupCode);
}

export function studentMe() {
  return authed<StudentContext>("GET", "/api/v1/student/me");
}

export function syncStudentProfile(displayName?: string) {
  return request<{ actor_id: string; display_name: string; actor_type: string; is_new: boolean }>(
    "POST",
    "/api/v1/student/auth/sync",
    displayName ? { display_name: displayName } : {},
    { tokenOverride: pass() },
  );
}

// Membership endpoints are account-only on the backend — the join page
// of a shared group device must not reject an account holder because a
// group pass happens to be present.
const accountPass = () => getStudentToken();

function accountAuthed<T>(method: string, path: string, body?: unknown): Promise<T> {
  return request<T>(method, path, body, { tokenOverride: accountPass() });
}

export function joinStudentClassroom(code: string) {
  return accountAuthed<{
    membership_id: string;
    classroom_id: string;
    name: string;
    grade_level: string;
    joined_at: string;
    reactivated: boolean;
  }>("POST", "/api/v1/student/classrooms/join", { code });
}

export function studentClassrooms() {
  return accountAuthed<StudentClassroom[]>("GET", "/api/v1/student/classrooms");
}

export function studentDashboard() {
  return authed<StudentDashboard>("GET", "/api/v1/student/dashboard");
}

export function studentExperiments(params: {
  subject?: string;
  grade?: number;
  topic?: string;
  search?: string;
  assigned_only?: boolean;
} = {}) {
  const query = new URLSearchParams();
  if (params.subject) query.set("subject", params.subject);
  if (params.grade !== undefined) query.set("grade", String(params.grade));
  if (params.topic) query.set("topic", params.topic);
  if (params.search) query.set("search", params.search);
  if (params.assigned_only) query.set("assigned_only", "true");
  const suffix = query.toString() ? `?${query.toString()}` : "";
  return authed<StudentExperiment[]>("GET", `/api/v1/student/experiments${suffix}`);
}

export function studentExperiment(id: string) {
  return authed<StudentExperiment>("GET", `/api/v1/student/experiments/${encodeURIComponent(id)}`);
}

export function studentAssignments() {
  return authed<StudentAssignment[]>("GET", "/api/v1/student/assignments");
}

export function studentAssignment(id: string) {
  return authed<StudentAssignment>("GET", `/api/v1/student/assignments/${encodeURIComponent(id)}`);
}

export function studentProgress() {
  return authed<StudentProgress>("GET", "/api/v1/student/progress");
}

export function studentResources(params: { subject?: string; grade?: number; search?: string } = {}) {
  const query = new URLSearchParams();
  if (params.subject) query.set("subject", params.subject);
  if (params.grade !== undefined) query.set("grade", String(params.grade));
  if (params.search) query.set("search", params.search);
  const suffix = query.toString() ? `?${query.toString()}` : "";
  return authed<StudentResource[]>("GET", `/api/v1/student/resources${suffix}`);
}

export { API_URL };
