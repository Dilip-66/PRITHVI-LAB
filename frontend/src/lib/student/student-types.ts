export type Subject = "physics" | "chemistry" | "mathematics";
export type ExperimentStatus =
  | "assigned"
  | "in_progress"
  | "submitted"
  | "returned"
  | "completed"
  | "available"
  | "coming_soon"
  | "not_started";

export interface StudentClassroom {
  membership_id: string;
  classroom_id: string;
  name: string;
  grade_level: string;
  academic_year: string;
  joined_at: string;
}

export interface StudentContext {
  actor_id: string;
  display_name: string;
  kind: "account" | "group";
  access_mode: string;
  session_title: string | null;
  session_status: string | null;
  group_name: string | null;
  classroom_name: string | null;
  classrooms: StudentClassroom[];
  joined_classrooms: number;
  attempt_id: string | null;
}

export interface StudentDashboardExperiment {
  id: string;
  title: string;
  subject: Subject;
  grade: number;
  status: ExperimentStatus | "not_started";
  progress_percent: number;
  route: string;
  session_title?: string;
  classroom_name?: string | null;
}

export interface StudentDashboard {
  kind: "account" | "group";
  student: {
    display_name: string;
    class_name: string;
    classroom_name?: string | null;
    classrooms: StudentClassroom[];
    joined_classrooms: number;
    group_name: string | null;
    school_name: string;
    session_title: string | null;
    session_status: string | null;
    access_mode: string;
    members: Array<{ actor_id: string; display_name: string; is_leader: boolean }>;
  };
  counts: {
    assigned: number;
    in_progress: number;
    completed: number;
    pending_submission: number;
  };
  assigned_experiments: StudentDashboardExperiment[];
  continue_learning: StudentDashboardExperiment | null;
  recent_activity: Array<{ kind: string; label: string; at: string }>;
}

export interface StudentExperiment {
  id: string;
  title: string;
  subject: Subject;
  grade: number;
  topic: string;
  description: string;
  learning_objective: string;
  duration_minutes: number;
  apparatus: string[];
  route: string;
  theory_route: string | null;
  status: ExperimentStatus;
  progress_percent: number;
  is_assigned: boolean;
  attempt_status?: ExperimentStatus;
  attempt_id?: string | null;
  member_count?: number;
}

export interface StudentAssignment {
  id: string;
  title: string;
  experiment_id: string;
  experiment_title: string;
  subject: Subject;
  status: ExperimentStatus | "not_started";
  progress_percent: number;
  started_at: string | null;
  session_status: string;
  access_mode: string;
  classroom_name?: string | null;
  classroom_id?: string | null;
  attempt_id?: string | null;
  attempt_status?: string;
  review_decision?: string | null;
  review_feedback?: string | null;
  review_reviewed_revision?: number | null;
  review_at?: string | null;
}

export interface StudentProgress {
  assigned_total: number;
  completed: number;
  in_progress: number;
  awaiting_review: number;
  returned: number;
  history: Array<{
    session_id: string;
    session_title: string;
    experiment_title: string;
    attempt_id: string;
    status: string;
    revision_number: number;
    updated_at: string;
    review_decision: string | null;
    review_feedback: string | null;
  }>;
  revision_number: number | null;
  group_name: string | null;
}

export interface StudentResource {
  id: string;
  title: string;
  subject: Subject;
  grade: number;
  type: "note" | "formula_sheet" | "apparatus_guide" | "safety" | "video" | "document";
  description: string;
  href: string;
  downloadable: boolean;
  experiment_ids: string[];
}
