/**
 * PRITHVIX API client.
 *
 * Talks to the FastAPI backend through NEXT_PUBLIC_API_URL. Auth uses a
 * Supabase access token pasted by the user (the browser has no Supabase
 * auth flow wired yet) — it is kept in sessionStorage and cleared when the
 * tab closes. Never put secrets in NEXT_PUBLIC_* variables.
 */

export const API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

const TOKEN_KEY = "prithvix_token";
const STUDENT_TOKEN_KEY = "prithvix_student_token";

export function getStudentToken(): string {
  if (typeof window === "undefined") return "";
  return window.sessionStorage.getItem(STUDENT_TOKEN_KEY) ?? "";
}

export function setStudentToken(token: string): void {
  if (typeof window === "undefined") return;
  if (token.trim()) {
    window.sessionStorage.setItem(STUDENT_TOKEN_KEY, token.trim());
  } else {
    window.sessionStorage.removeItem(STUDENT_TOKEN_KEY);
  }
}

const STUDENT_ACTOR_ID_KEY = "prithvix_student_actor_id";

export function getStudentActorId(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(STUDENT_ACTOR_ID_KEY) ?? null;
}

export function setStudentActorId(actorId: string): void {
  if (typeof window === "undefined") return;
  if (actorId.trim()) {
    window.localStorage.setItem(STUDENT_ACTOR_ID_KEY, actorId.trim());
  } else {
    window.localStorage.removeItem(STUDENT_ACTOR_ID_KEY);
  }
}

export function getToken(): string {
  if (typeof window === "undefined") return "";
  return window.sessionStorage.getItem(TOKEN_KEY) ?? "";
}

export function setToken(token: string): void {
  if (typeof window === "undefined") return;
  if (token.trim()) {
    window.sessionStorage.setItem(TOKEN_KEY, token.trim());
  } else {
    window.sessionStorage.removeItem(TOKEN_KEY);
  }
}

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

type Json = Record<string, unknown>;

export async function request<T>(
  method: string,
  path: string,
  body?: unknown,
  { idempotent = false, tokenOverride }: { idempotent?: boolean; tokenOverride?: string } = {},
): Promise<T> {
  const token = tokenOverride ?? getToken();
  const headers: Record<string, string> = {
    Accept: "application/json",
  };

  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (idempotent) headers["Idempotency-Key"] = crypto.randomUUID();

  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError(
      `Backend unreachable at ${API_URL}. Start the API (uvicorn app.main:app) and point NEXT_PUBLIC_API_URL at it.`,
      0,
    );
  }

  const text = await response.text();
  let payload: unknown = null;
  if (text) {
    try {
      payload = JSON.parse(text) as Json;
    } catch {
      payload = null;
    }
  }

  if (!response.ok) {
    const detail =
      payload && typeof payload === "object" && "detail" in payload
        ? String((payload as Json).detail)
        : `Request failed with status ${response.status}.`;
    throw new ApiError(detail, response.status);
  }

  return payload as T;
}

/* ---------------- Classroom sessions & groups (teacher) -------------- */

export interface SessionCreateResponse {
  session_id: string;
  owner_actor_id: string;
  join_code: string | null;
  join_code_available: boolean;
  created_at: string;
  expires_at: string;
  status: string;
}

export interface ClassroomGroupDto {
  group_id: string;
  session_id: string;
  name: string;
  status: string;
  member_count?: number;
  created_at?: string;
}

export interface ClassroomGroupListResponse {
  groups: ClassroomGroupDto[];
}

export interface GroupMutationResponse {
  group_id?: string;
  [key: string]: unknown;
}

export function createClassroomSession(durationMinutes: number) {
  return request<SessionCreateResponse>(
    "POST",
    "/api/v1/classrooms/sessions",
    { duration_minutes: durationMinutes },
    { idempotent: true },
  );
}

export function createGroup(sessionId: string, name: string) {
  return request<ClassroomGroupDto>(
    "POST",
    `/api/v1/classrooms/sessions/${sessionId}/groups`,
    { name },
    { idempotent: true },
  );
}

export function listGroups(sessionId: string) {
  return request<ClassroomGroupListResponse>(
    "GET",
    `/api/v1/classrooms/sessions/${sessionId}/groups`,
  );
}

export function renameGroup(groupId: string, name: string) {
  return request<ClassroomGroupDto>(
    "PATCH",
    `/api/v1/classrooms/groups/${groupId}`,
    { name },
    { idempotent: true },
  );
}

export function archiveGroup(groupId: string) {
  return request<GroupMutationResponse>(
    "POST",
    `/api/v1/classrooms/groups/${groupId}/archive`,
    {},
    { idempotent: true },
  );
}

export function assignStudentToGroup(groupId: string, studentActorId: string) {
  return request<GroupMutationResponse>(
    "POST",
    `/api/v1/classrooms/groups/${groupId}/members`,
    { student_actor_id: studentActorId },
    { idempotent: true },
  );
}

export function appointGroupLeader(groupId: string, studentActorId: string) {
  return request<GroupMutationResponse>(
    "POST",
    `/api/v1/classrooms/groups/${groupId}/members/${studentActorId}/leader`,
    {},
    { idempotent: true },
  );
}

/* ---------------- Pendulum experiment (student) ---------------------- */

export interface PendulumConfigurationView {
  length_m: number;
  gravity_m_s2: number;
  release_angle_deg: number;
}

export interface PredictionView {
  submitted_at: string;
  predicted_period_s: number | null;
  explanation: string | null;
  confidence: number | null;
}

export interface TrialView {
  trial_number: number;
  entered_length: number;
  length_unit: string;
  entered_time: number;
  time_unit: string;
  oscillations_count: number;
  calculated_period_s: number | null;
  status: string;
  has_issue: boolean;
  issue_note: string | null;
  created_at: string;
}

export interface TheoryView {
  theoretical_period_s: number;
  model_name: string;
  model_version: string;
  created_at: string | null;
  assumptions: string[];
}

export interface PendulumExperimentResponse {
  id: string;
  group_id: string;
  title: string;
  status: string;
  revision_number: number;
  configuration: PendulumConfigurationView;
  prediction: PredictionView | null;
  theory: TheoryView | null;
  trials: TrialView[];
  explanation: string | null;
  created_at: string;
  updated_at: string;
}

export interface PendulumResults {
  experiment_id: string;
  theoretical_period_s: number;
  number_of_trials: number;
  trial_periods_s: number[];
  average_period_s: number;
  frequency_hz: number;
  standard_deviation_s: number | null;
  standard_error_s: number | null;
  relative_uncertainty_percent: number | null;
  absolute_difference_s: number | null;
  percentage_error_percent: number | null;
  prediction_absolute_error_s: number | null;
  prediction_percentage_error_percent: number | null;
}

export function createPendulumExperiment(input: {
  groupId: string;
  title: string;
  length_m: number;
  gravity_m_s2: number;
  release_angle_deg: number;
}) {
  return request<PendulumExperimentResponse>(
    "POST",
    `/api/v1/experiments/groups/${input.groupId}/pendulum`,
    {
      title: input.title,
      length_m: input.length_m,
      gravity_m_s2: input.gravity_m_s2,
      release_angle_deg: input.release_angle_deg,
    },
  );
}

export function getPendulumExperiment(experimentId: string) {
  return request<PendulumExperimentResponse>(
    "GET",
    `/api/v1/experiments/${experimentId}`,
  );
}

export function savePrediction(
  experimentId: string,
  body: {
    predicted_period_s: number | null;
    explanation: string | null;
    confidence: number | null;
  },
) {
  return request<PendulumExperimentResponse>(
    "PUT",
    `/api/v1/experiments/${experimentId}/prediction`,
    body,
  );
}

export function addTrial(
  experimentId: string,
  body: {
    oscillations_count: number;
    measured_time_s: number;
    trial_number?: number;
    observation_note?: string | null;
  },
) {
  return request<PendulumExperimentResponse>(
    "POST",
    `/api/v1/experiments/${experimentId}/trials`,
    body,
  );
}

export function getPendulumResults(experimentId: string) {
  return request<PendulumResults>(
    "GET",
    `/api/v1/experiments/${experimentId}/results`,
  );
}

export function saveExplanation(experimentId: string, explanation: string) {
  return request<PendulumExperimentResponse>(
    "PUT",
    `/api/v1/experiments/${experimentId}/explanation`,
    { explanation },
  );
}

export function submitPendulumExperiment(
  experimentId: string,
  reason?: string,
) {
  return request<PendulumExperimentResponse>(
    "POST",
    `/api/v1/experiments/${experimentId}/submit`,
    reason ? { reason } : {},
  );
}

/* ================================================================== */
/* Classroom investigations (teacher)                                  */
/* ================================================================== */

const GROUP_PASS_KEY = "prithvix_group_pass";

export function getGroupToken(): string {
  if (typeof window === "undefined") return "";
  return window.sessionStorage.getItem(GROUP_PASS_KEY) ?? "";
}

export function setGroupToken(token: string): void {
  if (typeof window === "undefined") return;
  if (token.trim()) {
    window.sessionStorage.setItem(GROUP_PASS_KEY, token.trim());
  } else {
    window.sessionStorage.removeItem(GROUP_PASS_KEY);
  }
}

export function getAuthMe() {
  return request<{ actor_id: string; actor_type: string; display_name: string; status: string }>(
    "GET",
    "/api/v1/auth/me",
  );
}

export function postLogout() {
  return request<{ status: string }>("POST", "/api/v1/auth/logout", {});
}

export interface ClassroomView {
  classroom_id: string;
  name: string;
  grade_level: string;
  academic_year: string;
  status: string;
  created_at: string;
  updated_at: string;
  session_count: number;
  group_count: number;
  active_group_count: number;
}

export function listClassrooms() {
  return request<ClassroomView[]>("GET", "/api/v1/classrooms");
}

export function createClassroom(input: { name: string; grade_level: string; academic_year: string }) {
  return request<ClassroomView>("POST", "/api/v1/classrooms", input);
}

export function getClassroom(classroomId: string) {
  return request<ClassroomView>("GET", `/api/v1/classrooms/${classroomId}`);
}

export function updateClassroom(classroomId: string, input: Partial<{ name: string; grade_level: string; academic_year: string; status: string }>) {
  return request<ClassroomView>("PATCH", `/api/v1/classrooms/${classroomId}`, input);
}

export interface ClassroomMemberView {
  membership_id: string;
  actor_id: string;
  display_name: string;
  joined_at: string;
  status: string;
}

export function rotateClassroomJoinCode(classroomId: string) {
  return request<{ join_code: string; rotated_at: string }>(
    "POST",
    `/api/v1/classrooms/${classroomId}/join-code/rotate`,
  );
}

export function listClassroomMembers(classroomId: string) {
  return request<ClassroomMemberView[]>("GET", `/api/v1/classrooms/${classroomId}/members`);
}

export function removeClassroomMember(classroomId: string, membershipId: string) {
  return request<void>(
    "DELETE",
    `/api/v1/classrooms/${classroomId}/members/${membershipId}`,
  );
}

export interface InvestigationSessionView {
  session_id: string;
  classroom_id: string | null;
  classroom_name?: string | null;
  title: string;
  experiment_key: string;
  experiment_version: string;
  access_mode: "shared_device" | "student_devices";
  status: "draft" | "active" | "paused" | "closed" | "expired";
  created_at: string;
  expires_at: string;
  started_at: string | null;
  paused_at: string | null;
  closed_at: string | null;
  group_count: number;
  submitted_count: number;
  reviewed_count: number;
  join_code?: string | null;
  group_codes?: Record<string, string>;
}

export function createInvestigationSession(input: {
  classroom_id: string;
  title: string;
  access_mode: "shared_device" | "student_devices";
  experiment_key?: string;
  experiment_version?: string;
  groups?: string[] | null;
}) {
  return request<InvestigationSessionView>("POST", "/api/v1/investigation-sessions", input);
}

export function listInvestigationSessions(classroomId?: string) {
  const suffix = classroomId ? `?classroom_id=${encodeURIComponent(classroomId)}` : "";
  return request<InvestigationSessionView[]>("GET", `/api/v1/investigation-sessions${suffix}`);
}

export function getInvestigationSession(sessionId: string) {
  return request<InvestigationSessionView>("GET", `/api/v1/investigation-sessions/${sessionId}`);
}

export function updateInvestigationSession(sessionId: string, input: { title?: string; access_mode?: "shared_device" | "student_devices" }) {
  return request<InvestigationSessionView>("PATCH", `/api/v1/investigation-sessions/${sessionId}`, input);
}

export function startInvestigationSession(sessionId: string) {
  return request<InvestigationSessionView & { join_code: string | null; group_codes: Record<string, string> }>(
    "POST",
    `/api/v1/investigation-sessions/${sessionId}/start`,
    {},
  );
}

export function pauseInvestigationSession(sessionId: string) {
  return request<InvestigationSessionView>("POST", `/api/v1/investigation-sessions/${sessionId}/pause`, {});
}

export function resumeInvestigationSession(sessionId: string) {
  return request<InvestigationSessionView>("POST", `/api/v1/investigation-sessions/${sessionId}/resume`, {});
}

export function closeInvestigationSession(sessionId: string) {
  return request<InvestigationSessionView>("POST", `/api/v1/investigation-sessions/${sessionId}/close`, {});
}

export interface GroupMemberView {
  actor_id: string;
  display_name: string;
  is_leader: boolean;
  role: string | null;
}

export interface InvestigationGroupView {
  group_id: string;
  name: string;
  status: string;
  member_count: number;
  members: GroupMemberView[];
  attempt_id: string | null;
  attempt_status: string;
}

export function listInvestigationGroups(sessionId: string) {
  return request<InvestigationGroupView[]>("GET", `/api/v1/investigation-sessions/${sessionId}/groups`);
}

export function createInvestigationGroup(sessionId: string, name: string) {
  return request<Record<string, unknown>>("POST", `/api/v1/investigation-sessions/${sessionId}/groups`, { name });
}

export function bulkCreateInvestigationGroups(sessionId: string, count: number, prefix = "Group") {
  return request<{ created: Array<{ group_id: string; name: string; status: string }> }>(
    "POST",
    `/api/v1/investigation-sessions/${sessionId}/groups/bulk`,
    { count, prefix },
  );
}

export function renameInvestigationGroup(sessionId: string, groupId: string, name: string) {
  return request<Record<string, unknown>>("PATCH", `/api/v1/investigation-sessions/${sessionId}/groups/${groupId}`, { name });
}

export function archiveInvestigationGroup(sessionId: string, groupId: string) {
  return request<Record<string, unknown>>("POST", `/api/v1/investigation-sessions/${sessionId}/groups/${groupId}/archive`, {});
}

export function addInvestigationMember(sessionId: string, groupId: string, displayName: string) {
  return request<{ actor_id: string; display_name: string }>(
    "POST",
    `/api/v1/investigation-sessions/${sessionId}/groups/${groupId}/members`,
    { display_name: displayName },
  );
}

export function removeInvestigationMember(sessionId: string, groupId: string, studentActorId: string) {
  return request<Record<string, unknown>>(
    "DELETE",
    `/api/v1/investigation-sessions/${sessionId}/groups/${groupId}/members/${studentActorId}`,
  );
}

export function moveInvestigationMember(sessionId: string, groupId: string, studentActorId: string, targetGroupId: string) {
  return request<Record<string, unknown>>(
    "POST",
    `/api/v1/investigation-sessions/${sessionId}/groups/${groupId}/members/${studentActorId}/move`,
    { target_group_id: targetGroupId },
  );
}

export function distributeStudents(sessionId: string, names: string[], groupSize = 4) {
  return request<{ assigned: Array<{ actor_id: string; display_name: string; group_id: string; group_name: string }>; groups_created: Array<{ group_id: string; name: string }> }>(
    "POST",
    `/api/v1/investigation-sessions/${sessionId}/members/distribute`,
    { names, group_size: groupSize },
  );
}

export function assignGroupRoles(sessionId: string, groupId: string, assignments: Array<{ actor_id: string; role: string }>) {
  return request<{ assignments: Array<{ assignment_id: string; actor_id: string; role: string }> }>(
    "POST",
    `/api/v1/investigation-sessions/${sessionId}/groups/${groupId}/roles`,
    { assignments },
  );
}

export function rotateGroupRoles(sessionId: string, groupId: string, steps = 1) {
  return request<{ assignments: Array<{ assignment_id: string; actor_id: string; role: string }> }>(
    "POST",
    `/api/v1/investigation-sessions/${sessionId}/groups/${groupId}/roles/rotate`,
    { steps },
  );
}

export function listGroupRoles(sessionId: string) {
  return request<{ assignments: Array<{ assignment_id: string; group_id: string; actor_id: string; role: string }> }>(
    "GET",
    `/api/v1/investigation-sessions/${sessionId}/roles`,
  );
}

export function regenerateAccessCodes(sessionId: string) {
  return request<{ session_id: string; join_code: string; group_codes: Record<string, string> }>(
    "POST",
    `/api/v1/investigation-sessions/${sessionId}/access-codes`,
    {},
  );
}

export function revokeAccessCodes(sessionId: string) {
  return request<{ session_id: string; revoked: number }>(
    "POST",
    `/api/v1/investigation-sessions/${sessionId}/access-codes/revoke`,
    {},
  );
}

export interface SharedDeviceStateView {
  session_id: string;
  access_mode: string;
  status: string;
  active_group_id: string | null;
  active_group_name: string | null;
  locked: boolean;
  updated_at: string;
}

export function sharedDeviceActivate(sessionId: string, groupId: string) {
  return request<{ session_id: string; group_id: string; group_name: string; token: string; attempt_id: string | null }>(
    "POST",
    `/api/v1/investigation-sessions/${sessionId}/shared-device/activate`,
    { group_id: groupId },
  );
}

export function sharedDeviceSwitch(sessionId: string, groupId: string) {
  return sharedDeviceActivate(sessionId, groupId);
}

export function sharedDeviceLock(sessionId: string) {
  return request<{ session_id: string; active_group_id: string | null; locked: boolean; updated_at: string }>(
    "POST",
    `/api/v1/investigation-sessions/${sessionId}/shared-device/lock`,
    {},
  );
}

export function sharedDeviceUnlock(sessionId: string) {
  return request<{ session_id: string; active_group_id: string | null; locked: boolean; updated_at: string }>(
    "POST",
    `/api/v1/investigation-sessions/${sessionId}/shared-device/unlock`,
    {},
  );
}

export function sharedDeviceState(sessionId: string) {
  return request<SharedDeviceStateView>("GET", `/api/v1/investigation-sessions/${sessionId}/shared-device/state`);
}

export interface GroupProgressView {
  group_id: string;
  group_name: string;
  member_count: number;
  attempt_id: string | null;
  attempt_status: string;
  stage: string;
  revision_number: number | null;
  prediction_saved: boolean;
  trial_count: number;
  explanation_saved: boolean;
  submitted_at: string | null;
  last_activity_at: string | null;
  review_decision: string | null;
}

export interface SessionProgressView {
  session_id: string;
  status: string;
  access_mode: string;
  active_group_id: string | null;
  workspace_locked: boolean;
  groups: GroupProgressView[];
  total_groups: number;
  submitted_count: number;
  reviewed_count: number;
  completion_percent: number;
}

export function getSessionProgress(sessionId: string) {
  return request<SessionProgressView>("GET", `/api/v1/investigation-sessions/${sessionId}/progress`);
}

export interface GroupResultRow {
  group_id: string;
  group_name: string;
  attempt_id: string | null;
  attempt_status: string;
  predicted_period_s: number | null;
  theoretical_period_s: number | null;
  average_period_s: number | null;
  trial_count: number;
  percentage_error_percent: number | null;
  prediction_percentage_error_percent: number | null;
  explanation_saved: boolean;
  review_decision: string | null;
  reviewed_revision_number: number | null;
}

export interface SessionResultsView {
  session_id: string;
  title: string;
  classroom_name: string | null;
  experiment_key: string;
  experiment_version: string;
  access_mode: string;
  status: string;
  started_at: string | null;
  closed_at: string | null;
  total_groups: number;
  started_groups: number;
  submitted_groups: number;
  accepted_groups: number;
  returned_groups: number;
  rejected_groups: number;
  pending_reviews: number;
  groups: GroupResultRow[];
}

export function getSessionResults(sessionId: string) {
  return request<SessionResultsView>("GET", `/api/v1/investigation-sessions/${sessionId}/results`);
}

export interface RecentInvestigationView {
  session_id: string;
  title: string;
  classroom_name: string | null;
  status: string;
  access_mode: string;
  group_count: number;
  submitted_count: number;
  completion_percent: number;
  pending_review_count: number;
  updated_at: string;
}

export interface PendingReviewItemView {
  experiment_id: string;
  session_id: string;
  session_title: string;
  classroom_name: string | null;
  group_id: string;
  group_name: string;
  submitted_at: string | null;
  revision_number: number;
  attempt_status: string;
  latest_decision: string | null;
}

export interface TeacherOverviewView {
  teacher_name: string;
  active_investigations: number;
  total_classrooms: number;
  total_groups: number;
  pending_reviews: number;
  reviewed_submissions: number;
  completed_investigations: number;
  recent_investigations: RecentInvestigationView[];
  pending_review_items: PendingReviewItemView[];
}

export function getTeacherOverview() {
  return request<TeacherOverviewView>("GET", "/api/v1/teacher/overview");
}

export interface TeacherInvitationResponse {
  invitation_id: string;
  email: string;
  token: string;
  expires_at: string;
}

export interface TeacherInvitationListItem {
  invitation_id: string;
  email: string;
  expires_at: string;
  used_at: string | null;
  created_at: string;
  is_active: boolean;
}

export function createTeacherInvitation(email: string) {
  return request<TeacherInvitationResponse>("POST", "/api/v1/teacher/invitations", { email });
}

export function listTeacherInvitations() {
  return request<TeacherInvitationListItem[]>("GET", "/api/v1/teacher/invitations");
}

export async function classroomInvestigationSummary(classroomId: string) {
  return request<Record<string, unknown>>("GET", `/api/v1/classrooms/${classroomId}/investigation-summary`);
}

/* ================= Student access (group passes) ================== */

export interface StudentJoinView {
  session_id: string;
  title: string;
  experiment_key: string;
  experiment_version: string;
  access_mode: string;
  status: string;
}

export function studentJoin(sessionCode: string) {
  return request<StudentJoinView>("POST", "/api/v1/student-access/join", { session_code: sessionCode }, { tokenOverride: "" });
}

export interface GroupAccessView {
  session_id: string;
  title: string;
  experiment_key: string;
  experiment_version: string;
  access_mode: string;
  token: string;
  attempt_id: string | null;
  group: InvestigationGroupView;
}

export function studentAuthorizeGroup(sessionCode: string, groupCode: string) {
  return request<GroupAccessView>(
    "POST",
    "/api/v1/student-access/authorize-group",
    { session_code: sessionCode, group_code: groupCode },
    { tokenOverride: "" },
  );
}

export function studentMe() {
  return request<{
    session_id: string;
    title: string;
    experiment_key: string;
    experiment_version: string;
    access_mode: string;
    status: string;
    attempt_id: string | null;
    group: InvestigationGroupView;
  }>("GET", "/api/v1/student-access/me", undefined, { tokenOverride: getGroupToken() });
}

export interface GroupAttemptView {
  attempt_id: string;
  session_id: string;
  group_id: string;
  title: string;
  status: string;
  revision_number: number;
  experiment_type?: string;
  configuration: { length_m: number; gravity_m_s2: number; release_angle_deg: number };
  measurement_configuration?: MeasurementConfigurationView | null;
  measurement_readings?: MeasurementReadingView[];
  measurement_prediction?: MeasurementPredictionView | null;
  calorimetry_configuration?: CalorimetryConfigurationView | null;
  calorimetry_prediction?: CalorimetryPredictionView | null;
  calorimetry_observations?: CalorimetryObservationView[];
  bisection_configuration?: BisectionConfigurationView | null;
  bisection_prediction?: BisectionPredictionView | null;
  bisection_result?: BisectionResultView | null;
  prediction: { submitted_at: string; predicted_period_s: number | null; explanation: string | null; confidence: number | null } | null;
  theory: { theoretical_period_s: number; model_name: string; model_version: string; assumptions: string[] } | null;
  simulation?: { simulated_period_s: number; simulation_version: string; observations: number[]; created_at: string } | null;
  trials: Array<{ trial_number: number; entered_length: number; length_unit: string; entered_time: number; time_unit: string; oscillations_count: number; calculated_period_s: number | null; status: string; has_issue: boolean; issue_note: string | null; created_at: string }>;
  explanation: string | null;
  updated_at: string;
}

/* ---------------- Precision measurement evidence ---------------- */

export interface MeasurementConfigurationView {
  instrument: "vernier_caliper" | "micrometer";
  unit: string;
  zero_error_mm: number;
  zero_correction_mm: number;
  least_count_mm: number;
  main_scale_division_mm: number;
  vernier_divisions: number;
  pitch_mm: number;
  thimble_divisions: number;
  max_range_mm: number | null;
}

export interface MeasurementReadingView {
  trial_number: number;
  main_scale_reading_mm: number;
  scale_division: number;
  observed_mm: number;
  zero_error_mm: number;
  corrected_mm: number;
  status: string;
  note: string | null;
  created_at: string;
}

export interface MeasurementPredictionView {
  submitted_at: string;
  predicted_value_mm: number;
  explanation: string | null;
  confidence: number | null;
}

export interface MeasurementResultsView {
  experiment_id: string;
  instrument: string;
  unit: string;
  least_count_mm: number;
  zero_error_mm: number;
  zero_correction_mm: number;
  number_of_readings: number;
  trial_corrected_mm: number[];
  mean_corrected_mm: number;
  standard_deviation_mm: number | null;
  standard_error_mm: number | null;
  combined_uncertainty_mm: number | null;
  predicted_value_mm: number | null;
  prediction_absolute_error_mm: number | null;
  prediction_percentage_error_percent: number | null;
}

export interface MeasurementConfigurationPayload {
  unit?: string;
  zero_error_mm?: number;
  main_scale_division_mm?: number;
  vernier_divisions?: number;
  pitch_mm?: number;
  thimble_divisions?: number;
  max_range_mm?: number | null;
}

export function addMeasurementReadingAuthed(
  attemptId: string,
  body: {
    main_scale_reading_mm: number;
    scale_division: number;
    trial_number?: number;
    note?: string | null;
  },
  token: string,
) {
  return request<GroupAttemptView>(
    "POST",
    `/api/v1/experiments/${attemptId}/readings`,
    body,
    { tokenOverride: token },
  );
}

export function saveMeasurementPredictionAuthed(
  attemptId: string,
  body: { predicted_value_mm: number; explanation?: string | null; confidence?: number | null },
  token: string,
) {
  return request<GroupAttemptView>(
    "PUT",
    `/api/v1/experiments/${attemptId}/measurement-prediction`,
    body,
    { tokenOverride: token },
  );
}

export function updateMeasurementConfigurationAuthed(
  attemptId: string,
  body: MeasurementConfigurationPayload,
  token: string,
) {
  return request<GroupAttemptView>(
    "PUT",
    `/api/v1/experiments/${attemptId}/measurement-configuration`,
    body,
    { tokenOverride: token },
  );
}

export function getMeasurementResultsAuthed(attemptId: string, token: string) {
  return request<MeasurementResultsView>(
    "GET",
    `/api/v1/experiments/${attemptId}/measurement-results`,
    undefined,
    { tokenOverride: token },
  );
}

/* ---------------- Solution calorimetry evidence ---------------- */

export interface CalorimetryConfigurationView {
  solution_mass_g: number;
  specific_heat_capacity_j_g_k: number;
  calorimeter_heat_capacity_j_k: number;
  acid_concentration_mol_l: number;
  acid_volume_ml: number;
  base_concentration_mol_l: number;
  base_volume_ml: number;
  acid_mol: number;
  base_mol: number;
  limiting_reagent: string;
  moles_neutralized_mol: number;
}

export interface CalorimetryPredictionView {
  submitted_at: string;
  predicted_molar_enthalpy_kj_mol: number;
  explanation: string | null;
  confidence: number | null;
}

export interface CalorimetryObservationView {
  trial_number: number;
  initial_temperature_c: number;
  final_temperature_c: number;
  delta_t_c: number;
  status: string;
  note: string | null;
  created_at: string;
}

export interface CalorimetryObservationResultView {
  trial_number: number;
  initial_temperature_c: number;
  final_temperature_c: number;
  delta_t_c: number;
  q_solution_j: number;
  q_calorimeter_j: number;
  q_reaction_j: number;
  heat_released_kj: number;
  molar_enthalpy_kj_mol: number;
}

export interface CalorimetryResultsView {
  experiment_id: string;
  number_of_observations: number;
  solution_mass_g: number;
  specific_heat_capacity_j_g_k: number;
  calorimeter_heat_capacity_j_k: number;
  acid_mol: number;
  base_mol: number;
  limiting_reagent: string;
  moles_neutralized_mol: number;
  observation_results: CalorimetryObservationResultView[];
  mean_molar_enthalpy_kj_mol: number;
  standard_deviation_kj_mol: number | null;
  standard_error_kj_mol: number | null;
  predicted_molar_enthalpy_kj_mol: number | null;
  prediction_absolute_error_kj_mol: number | null;
  prediction_percentage_error_percent: number | null;
  assumptions: string[];
}


export interface BisectionConfigurationView {
  expression: string;
  lower_bound: number;
  upper_bound: number;
  tolerance: number;
  max_iterations: number;
}

export interface BisectionPredictionView {
  submitted_at: string;
  predicted_root: number;
  explanation: string | null;
  confidence: number | null;
}

export interface BisectionIterationView {
  iteration: number;
  left_endpoint: number;
  right_endpoint: number;
  midpoint: number;
  f_left: number;
  f_right: number;
  f_mid: number;
  interval_width: number;
  error_estimate: number;
}

export interface BisectionResultView {
  root: number;
  residual: number;
  absolute_residual: number;
  converged: boolean;
  convergence_status: string;
  termination_reason: string;
  iterations: BisectionIterationView[];
  final_lower: number;
  final_upper: number;
  final_interval_width: number;
  error_estimate: number;
}
export interface CalorimetryConfigurationPayload {
  solution_mass_g?: number;
  specific_heat_capacity_j_g_k?: number;
  calorimeter_heat_capacity_j_k?: number;
  acid_concentration_mol_l?: number;
  acid_volume_ml?: number;
  base_concentration_mol_l?: number;
  base_volume_ml?: number;
}

export function updateCalorimetryConfigurationAuthed(
  attemptId: string,
  body: CalorimetryConfigurationPayload,
  token: string,
) {
  return request<GroupAttemptView>(
    "PUT",
    `/api/v1/experiments/${attemptId}/calorimetry-configuration`,
    body,
    { tokenOverride: token },
  );
}

export function saveCalorimetryPredictionAuthed(
  attemptId: string,
  body: { predicted_molar_enthalpy_kj_mol: number; explanation?: string | null; confidence?: number | null },
  token: string,
) {
  return request<GroupAttemptView>(
    "PUT",
    `/api/v1/experiments/${attemptId}/calorimetry-prediction`,
    body,
    { tokenOverride: token },
  );
}

export function addCalorimetryObservationAuthed(
  attemptId: string,
  body: {
    initial_temperature_c: number;
    final_temperature_c: number;
    trial_number?: number;
    note?: string | null;
  },
  token: string,
) {
  return request<GroupAttemptView>(
    "POST",
    `/api/v1/experiments/${attemptId}/calorimetry-observations`,
    body,
    { tokenOverride: token },
  );
}

export function getCalorimetryResultsAuthed(attemptId: string, token: string) {
  return request<CalorimetryResultsView>(
    "GET",
    `/api/v1/experiments/${attemptId}/calorimetry-results`,
    undefined,
    { tokenOverride: token },
  );
}

/* ---------------- Bisection method evidence ---------------- */

export function saveBisectionPredictionAuthed(
  attemptId: string,
  body: { predicted_root: number; explanation: string | null; confidence: number | null },
  token: string,
) {
  return request<GroupAttemptView>(
    "PUT",
    `/api/v1/experiments/${attemptId}/bisection-prediction`,
    body,
    { tokenOverride: token },
  );
}

export function runBisectionAuthed(
  attemptId: string,
  body: {
    expression?: string;
    lower_bound?: number;
    upper_bound?: number;
    tolerance?: number;
    max_iterations?: number;
  },
  token: string,
) {
  return request<GroupAttemptView>(
    "POST",
    `/api/v1/experiments/${attemptId}/bisection-run`,
    body,
    { tokenOverride: token },
  );
}

export function getBisectionResultsAuthed(attemptId: string, token: string) {
  return request<GroupAttemptView>(
    "GET",
    `/api/v1/experiments/${attemptId}/bisection-results`,
    undefined,
    { tokenOverride: token },
  );
}

export function createOrGetGroupAttempt(input: {
  title?: string;
  length_m: number;
  gravity_m_s2?: number;
  release_angle_deg?: number;
  instrument?: "vernier_caliper" | "micrometer";
  unit?: string;
  zero_error_mm?: number;
  main_scale_division_mm?: number;
  vernier_divisions?: number;
  pitch_mm?: number;
  thimble_divisions?: number;
  max_range_mm?: number | null;
}) {
  return request<{ attempt_id: string; session_id: string; group_id: string; created: boolean }>(
    "POST",
    "/api/v1/group-attempts",
    input,
    { tokenOverride: getGroupToken() },
  );
}

export function getGroupAttempt(attemptId: string) {
  return request<GroupAttemptView>("GET", `/api/v1/group-attempts/${attemptId}`, undefined, { tokenOverride: getGroupToken() });
}

export function submitGroupAttempt(attemptId: string) {
  return request<GroupAttemptView & { submitted_now: boolean }>(
    "POST",
    `/api/v1/group-attempts/${attemptId}/submit`,
    {},
    { tokenOverride: getGroupToken() },
  );
}

export function recordGroupSimulation(attemptId: string, input: { simulated_period_s: number; simulation_version: string; observations?: number[] }) {
  return request<{ attempt_id: string; revision_number: number; simulation: { simulated_period_s: number; simulation_version: string; created_at: string } }>(
    "POST",
    `/api/v1/group-attempts/${attemptId}/simulation`,
    input,
    { tokenOverride: getGroupToken() },
  );
}

/* Experiment evidence calls, but scoped to the group pass when supplied. */
export function getPendulumExperimentAuthed(experimentId: string, token: string) {
  return request<PendulumExperimentResponse>("GET", `/api/v1/experiments/${experimentId}`, undefined, { tokenOverride: token });
}
export function savePredictionAuthed(
  experimentId: string,
  body: { predicted_period_s: number | null; explanation: string | null; confidence: number | null },
  token: string,
) {
  return request<PendulumExperimentResponse>("PUT", `/api/v1/experiments/${experimentId}/prediction`, body, { tokenOverride: token });
}
export function addTrialAuthed(
  experimentId: string,
  body: { oscillations_count: number; measured_time_s: number; trial_number?: number; observation_note?: string | null },
  token: string,
) {
  return request<PendulumExperimentResponse>("POST", `/api/v1/experiments/${experimentId}/trials`, body, { tokenOverride: token });
}
export function saveExplanationAuthed(experimentId: string, explanation: string, token: string) {
  return request<PendulumExperimentResponse>("PUT", `/api/v1/experiments/${experimentId}/explanation`, { explanation }, { tokenOverride: token });
}
export function getPendulumResultsAuthed(experimentId: string, token: string) {
  return request<PendulumResults>("GET", `/api/v1/experiments/${experimentId}/results`, undefined, { tokenOverride: token });
}

/* ================= Teacher reviews ================================== */

export interface ReviewQueueItem {
  experiment_id: string;
  session_id: string;
  session_title: string;
  classroom_name: string | null;
  group_id: string;
  group_name: string;
  submitted_at: string | null;
  revision_number: number;
  attempt_status: string;
  latest_decision: string | null;
}

export function getReviewQueue(params: { classroomId?: string; sessionId?: string; reviewStatus?: "pending" | "reviewed" } = {}) {
  const query = new URLSearchParams();
  if (params.classroomId) query.set("classroom_id", params.classroomId);
  if (params.sessionId) query.set("session_id", params.sessionId);
  if (params.reviewStatus) query.set("review_status", params.reviewStatus);
  const suffix = query.toString() ? `?${query.toString()}` : "";
  return request<ReviewQueueItem[]>("GET", `/api/v1/teacher-reviews/queue${suffix}`);
}

export interface ReviewDetailView {
  experiment_id: string;
  session_id: string;
  session_title: string;
  classroom_name: string | null;
  group_id: string;
  group_name: string;
  members: Array<{ actor_id: string; display_name: string; is_leader: boolean; role: string | null }>;
  revision_number: number;
  attempt_status: string;
  submitted_at: string | null;
  explanation: string | null;
  prediction: { submitted_at: string; predicted_period_s: number | null; explanation: string | null; confidence: number | null } | null;
  theory: { theoretical_period_s: number; model_name: string; model_version: string; assumptions: string[] } | null;
  simulation: { simulated_period_s: number; simulation_version: string; observations: number[]; created_at: string } | null;
  trials: GroupAttemptView["trials"];
  results: {
    // Pendulum aggregate
    number_of_trials?: number;
    trial_periods_s?: number[];
    average_period_s?: number;
    standard_deviation_s?: number | null;
    // Precision measurement aggregate
    instrument?: string;
    least_count_mm?: number;
    zero_error_mm?: number;
    zero_correction_mm?: number;
    number_of_readings?: number;
    mean_corrected_mm?: number;
    standard_error_mm?: number | null;
    combined_uncertainty_mm?: number | null;
    predicted_value_mm?: number | null;
    prediction_absolute_error_mm?: number | null;
    comparison: {
      reference: { source: string; period_s: number };
      comparisons: {
        simulation: { source: string; available: boolean; period_s: number | null; absolute_difference_s: number | null; percentage_error_percent: number | null };
        experiment: { source: string; available: boolean; period_s: number | null; absolute_difference_s: number | null; percentage_error_percent: number | null };
      };
    } | null;
  } | null;
  experiment_type?: string;
  measurement?: {
    configuration: {
      instrument: string;
      unit: string;
      least_count_mm: number;
      zero_error_mm: number;
      zero_correction_mm: number;
      main_scale_division_mm: number;
      vernier_divisions: number;
      pitch_mm: number;
      thimble_divisions: number;
    } | null;
    prediction: { submitted_at: string; predicted_value_mm: number; explanation: string | null; confidence: number | null } | null;
    readings: Array<{
      trial_number: number;
      main_scale_reading_mm: number;
      scale_division: number;
      observed_mm: number;
      zero_error_mm: number;
      corrected_mm: number;
      status: string;
      note: string | null;
      created_at: string;
    }>;
  } | null;
  calorimetry?: {
    configuration: CalorimetryConfigurationView | null;
    prediction: CalorimetryPredictionView | null;
    observations: CalorimetryObservationView[];
    results: CalorimetryResultsView | null;
  } | null;
  bisection?: {
    configuration: BisectionConfigurationView | null;
    prediction: BisectionPredictionView | null;
    result: BisectionResultView | null;
  } | null;
  revisions: Array<{ revision_id: string; revision_number: number; reason: string; created_at: string }>;
  reviews: Array<{ review_id: string; decision: string; feedback: string; reviewed_revision_number: number | null; reviewer_actor_id: string; created_at: string }>;
}

export function getReviewDetail(attemptId: string) {
  return request<ReviewDetailView>("GET", `/api/v1/teacher-reviews/${attemptId}`);
}

export function recordReviewDecision(
  attemptId: string,
  input: { decision: "accepted" | "returned_for_correction" | "rejected"; feedback: string; expected_revision_number?: number },
) {
  return request<{ review_id: string; experiment_id: string; decision: string; feedback: string; reviewed_revision_number: number | null; created_at: string; attempt_status: string }>(
    "POST",
    `/api/v1/teacher-reviews/${attemptId}/decision`,
    input,
  );
}

export interface ExperimentReportView {
  experiment_id: string;
  session_id: string;
  title: string;
  experiment_type: string;
  status: string;
  submitted_at: string | null;
  explanation: string | null;
  configuration: any | null;
  prediction: {
    predicted_period_s: number | null;
    predicted_value_mm: number | null;
    explanation: string | null;
    confidence: number | null;
  } | null;
  theory: {
    theoretical_period_s: number | null;
    model_name: string;
    model_version: string;
    assumptions: string[];
  } | null;
  simulation: {
    simulated_period_s: number | null;
    simulation_version: string;
    observations: number[];
  } | null;
  trials: Array<{
    trial_number: number;
    entered_length: number;
    length_unit: string;
    entered_time: number;
    time_unit: string;
    oscillations_count: number;
    calculated_period_s: number | null;
    status: string;
    has_issue: boolean;
    issue_note: string | null;
    created_at: string;
  }>;
  calorimetry: {
    configuration: {
      solution_mass_g: number;
      specific_heat_capacity_j_g_k: number;
      acid_concentration_mol_l: number;
      acid_volume_ml: number;
      base_concentration_mol_l: number;
      base_volume_ml: number;
      limiting_reagent: string;
      moles_neutralized_mol: number;
    } | null;
    observations: Array<{
      trial_number: number;
      initial_temperature_c: number;
      final_temperature_c: number;
      note: string | null;
      status: string;
      created_at: string;
    }>;
    results: {
      mean_molar_enthalpy_kj_mol: number | null;
    } | null;
  } | null;
  bisection: {
    root: number | null;
    residual: number | null;
    absolute_residual: number | null;
    converged: boolean | null;
    convergence_status: string | null;
    termination_reason: string | null;
    iterations_used: number | null;
    error_estimate: number | null;
    final_interval_width: number | null;
    prediction_absolute_error: number | null;
  } | null;
  comparison: {
    average_period_s: number | null;
    theoretical_period_s: number | null;
    percentage_error_percent: number | null;
    prediction_percentage_error_percent: number | null;
  } | null;
}

export function getExperimentReport(experimentId: string) {
  return request<ExperimentReportView>("GET", `/api/v1/teacher-reports/${experimentId}/report`);
}

export interface ClassroomSummaryView {
  classroom_id: string;
  name: string;
  grade_level: string;
  academic_year: string;
  status: string;
  total_investigations: number;
  accepted_groups: number;
  returned_groups: number;
  rejected_groups: number;
  pending_reviews: number;
  investigations: Array<{
    session_id: string;
    title: string;
    status: string;
    access_mode: string;
    experiment_key: string;
    experiment_version: string;
    total_groups: number;
    started_groups: number;
    submitted_groups: number;
    accepted_groups: number;
    returned_groups: number;
    rejected_groups: number;
    pending_reviews: number;
    submitted_at: string | null;
    closed_at: string | null;
  }>;
}

export function classroomSummary(classroomId: string) {
  return request<ClassroomSummaryView>("GET", `/api/v1/teacher-reports/classroom/${classroomId}/summary`);
}

export interface ExportReportCSVResponse {
  csv_base64: string;
  filename: string;
}

export function exportReportCSV(reportType: "classroom" | "teacher_overview" | "student_experiment", params: Record<string, string>) {
  return request<ExportReportCSVResponse>("GET", `/api/v1/teacher-reports/export/csv/${reportType}`, params);
}

export interface ExportReportPDFResponse {
  pdf_base64: string;
  filename: string;
}

export function exportReportPDF(reportType: "classroom" | "teacher_overview" | "student_experiment", params: Record<string, string>) {
  return request<ExportReportPDFResponse>("GET", `/api/v1/teacher-reports/export/pdf/${reportType}`, params);
}

export interface TeacherOverviewPDFResponse {
  pdf_base64: string;
  filename: string;
}

export function exportTeacherOverviewPDF() {
  return request<TeacherOverviewPDFResponse>("GET", `/api/v1/teacher-reports/export/pdf/teacher-overview`);
}
