"""Student learning portal aggregation.

Read-only projections over the existing investigation model. Never
creates a parallel concept: attempts, groups, sessions, reviews and
rewards all come from their existing repositories / of-work.
"""

from datetime import datetime
from uuid import UUID

from app.core.domain_errors import NotFoundError
from app.models.classroom import GroupStatus
from app.models.experiment import ExperimentStatus

EXPERIMENT_CATALOG: tuple[dict, ...] = (
    {
        "id": "simple-pendulum",
        "title": "Simple Pendulum",
        "subject": "physics",
        "grade": 9,
        "topic": "Mechanics",
        "description": "Predict the period, time 20 oscillations, compare with theory and defend your conclusion with recorded trials.",
        "learning_objective": "Determine the dependence of the period of a pendulum on its length.",
        "duration_minutes": 40,
        "apparatus": ["Retort stand & clamp", "String (1 m)", "Metal bob", "Stopwatch", "Metre scale"],
        "route": "/labzones/physics/pendulum",
        "theory_route": "/labzones/physics/pendulum#method",
        "status": "live",
    },
    {
        "id": "vernier-micrometer",
        "title": "Vernier & Micrometer Metrology",
        "subject": "physics",
        "grade": 9,
        "topic": "Measurement",
        "description": "Determine π from C = πd with a virtual precision workbench — calipers, micrometer and zero-error correction.",
        "learning_objective": "Read vernier calipers and micrometer screw gauges and determine least count and zero error.",
        "duration_minutes": 40,
        "apparatus": ["Vernier calipers", "Micrometer screw gauge", "Calibrated cylinders", "Circumference ribbon"],
        "route": "/labzones/physics/vernier",
        "theory_route": "/labzones/physics/vernier#method",
        "status": "live",
    },
    {
        "id": "micrometer",
        "title": "Micrometer Screw Gauge",
        "subject": "physics",
        "grade": 9,
        "topic": "Measurement",
        "description": "Read the sleeve and thimble, determine pitch and least count, correct for zero error and compare repeated readings of a thin specimen.",
        "learning_objective": "Measure a small dimension with a micrometer and express its uncertainty.",
        "duration_minutes": 40,
        "apparatus": ["Micrometer screw gauge", "Calibrated gauge blocks", "Lens paper", "Specimen sheet"],
        "route": "/labzones/physics/vernier",
        "theory_route": "/labzones/physics/vernier#method",
        "status": "live",
    },
    {
        "id": "solution-calorimetry-neutralization",
        "title": "Enthalpy of Neutralization",
        "subject": "chemistry",
        "grade": 10,
        "topic": "Chemical reactions",
        "description": "Measure the adiabatic temperature rise of a neutralization in a vacuum-insulated Dewar and regress ΔT against moles.",
        "learning_objective": "Determine the molar enthalpy of neutralization for a strong acid–strong base pair.",
        "duration_minutes": 45,
        "apparatus": ["Dewar calorimeter", "PTFE stirrer", "Thermistor probe", "Volumetric pipette", "NaOH + HCl"],
        "route": "/labzones/chemistry/calorimetry",
        "theory_route": "/labzones/chemistry/calorimetry#method",
        "status": "live",
    },
    {
        "id": "bisection-method-root-convergence",
        "title": "Bisection Method & Convergence",
        "subject": "mathematics",
        "grade": 10,
        "topic": "Numerical methods",
        "description": "Halve a root bracket step by step, regress log₂Δx against k and verify the asymptotic error constant C = 0.500.",
        "learning_objective": "Find a root by bisection and analyse its linear convergence.",
        "duration_minutes": 40,
        "apparatus": ["Calculator or CAS", "Graphing notebook", "f(x) = x³ − x − 2", "Bracket [1, 2]"],
        "route": "/labzones/mathematics/bisection",
        "theory_route": "/labzones/mathematics/bisection#method",
        "status": "live",
    },
    {
        "id": "ohms-law",
        "title": "Ohm's Law & Circuits",
        "subject": "physics",
        "grade": 9,
        "topic": "Electricity",
        "description": "Build series and parallel circuits, measure V and I, and verify the I–V relationship.",
        "learning_objective": "Determine resistance from V–I data.",
        "duration_minutes": 30,
        "apparatus": ["Resistors", "DC power supply", "Voltmeter", "Ammeter", "Breadboard"],
        "route": "/labzones/physics",
        "theory_route": None,
        "status": "coming_soon",
    },
    {
        "id": "acid-base",
        "title": "Acid–Base Titration",
        "subject": "chemistry",
        "grade": 10,
        "topic": "Reactions",
        "description": "Titrate a mystery acid against a known base, find the end-point and compute concentration.",
        "learning_objective": "Perform a titration and calculate molarity from concordant readings.",
        "duration_minutes": 45,
        "apparatus": ["Burette", "Pipette", "Conical flask", "Indicator", "Standardized NaOH"],
        "route": "/labzones/chemistry",
        "theory_route": None,
        "status": "coming_soon",
    },
)

RESOURCES: tuple[dict, ...] = (
    {"id": "res-pendulum-method", "title": "Simple Pendulum — method & theory", "subject": "physics", "grade": 9, "type": "note", "description": "Worked steps, formulas and the why behind each step of the pendulum investigation.", "href": "/labzones/physics/pendulum#method", "downloadable": False, "experiment_ids": ["simple-pendulum"]},
    {"id": "res-pendulum-report", "title": "Sample lab report — Simple Pendulum", "subject": "physics", "grade": 9, "type": "document", "description": "A worked example report with observations, graph and regression.", "href": "/physics/simple-pendulum/report/", "downloadable": False, "experiment_ids": ["simple-pendulum"]},
    {"id": "res-vernier-method", "title": "Vernier & micrometer — method & theory", "subject": "physics", "grade": 9, "type": "note", "description": "Least count, zero error, vernier coincidence and the C = πd regression.", "href": "/labzones/physics/vernier#method", "downloadable": False, "experiment_ids": ["vernier-micrometer"]},
    {"id": "res-calorimetry-method", "title": "Solution Calorimetry — method & theory", "subject": "chemistry", "grade": 10, "type": "note", "description": "Dewar setup, charging, baseline, injection, extrapolation and OLS regression.", "href": "/labzones/chemistry/calorimetry#method", "downloadable": False, "experiment_ids": ["solution-calorimetry-neutralization"]},
    {"id": "res-bisection-method", "title": "Bisection Method — method & theory", "subject": "mathematics", "grade": 10, "type": "note", "description": "Bolzano's theorem, interval halving and the log₂Δx linear regression.", "href": "/labzones/mathematics/bisection#method", "downloadable": False, "experiment_ids": ["bisection-method-root-convergence"]},
    {"id": "res-pendulum-safety", "title": "Lab safety for this investigation", "subject": "physics", "grade": 9, "type": "safety", "description": "Release angles, swing-path awareness and clamp discipline.", "href": "/labzones/physics/pendulum#method", "downloadable": False, "experiment_ids": ["simple-pendulum"]},
    {"id": "res-formula-mechanics", "title": "Formula sheet — Mechanics", "subject": "physics", "grade": 9, "type": "formula_sheet", "description": "T = 2π√(L/g), f = 1/T, v = ωL, energy and momentum sheets.", "href": "/labzones/physics", "downloadable": False, "experiment_ids": ["simple-pendulum"]},
    {"id": "res-formula-chemistry", "title": "Formula sheet — Thermochemistry", "subject": "chemistry", "grade": 10, "type": "formula_sheet", "description": "q = mcΔT, ΔH = −q/n, calorimeter constants and extrapolation.", "href": "/labzones/chemistry/calorimetry#method", "downloadable": False, "experiment_ids": ["solution-calorimetry-neutralization"]},
)

ACCESSIBLE_PREFIXES = ("physics", "chemistry", "mathematics")


def _catalog_map() -> dict:
    return {item["id"]: item for item in EXPERIMENT_CATALOG}


def _assigned_sessions_for_account(uow, ctx):
    """Active/paused investigation sessions in the student's classrooms."""
    pairs = []
    for _membership, classroom in ctx.memberships:
        for session in uow.investigation.list_sessions_by_classroom(classroom.classroom_id):
            if session.status.value in ("active", "paused"):
                pairs.append((classroom, session))
    pairs.sort(key=lambda pair: (pair[1].started_at or pair[1].created_at), reverse=True)
    return pairs


def _assignment_view(classroom, session):
    meta = _catalog_map().get(session.experiment_key)
    return {
        "id": str(session.session_id),
        "title": session.title,
        "experiment_id": session.experiment_key,
        "experiment_title": meta["title"] if meta else session.experiment_key,
        "subject": meta["subject"] if meta else "physics",
        "grade": meta["grade"] if meta else 9,
        "status": "assigned",
        "progress_percent": 0,
        "started_at": session.started_at.isoformat() if session.started_at else None,
        "session_status": session.status.value,
        "access_mode": "account",
        "classroom_name": classroom.name,
        "classroom_id": str(classroom.classroom_id),
        "attempt_id": None,
        "attempt_status": "not_started",
    }


def _account_classrooms(ctx):
    return [
        {
            "membership_id": str(membership.membership_id),
            "classroom_id": str(classroom.classroom_id),
            "name": classroom.name,
            "grade_level": classroom.grade_level,
            "academic_year": classroom.academic_year,
            "joined_at": membership.joined_at.isoformat(),
        }
        for membership, classroom in ctx.memberships
    ]


def _session_for_context(uow, ctx) :
    if ctx.token is None:
        return None
    return uow.investigation.get_investigation_session(ctx.token.session_id)


def _group_for_context(uow, ctx):
    if ctx.token is None:
        return None
    return uow.groups.get_by_id(ctx.token.group_id)


def _latest_attempt(uow, ctx):
    if ctx.token is None:
        return None
    return uow.investigation.get_latest_experiment_by_group(
        ctx.token.session_id, ctx.token.group_id
    )


def _latest_review(uow, experiment_id: UUID):
    reviews = uow.teacher_reviews.list_by_experiment(experiment_id)
    return reviews[0] if reviews else None


def _attempt_summary(experiment, review):
    if experiment is None:
        return {"status": "not_started", "progress_percent": 0}
    status = experiment.status.value
    if review is not None:
        decision = review.decision.value
        if decision in ("accepted", "approved"):
            return {"status": "completed", "progress_percent": 100}
        if decision in ("returned_for_correction", "needs_revision"):
            return {"status": "returned", "progress_percent": 75}
        return {"status": "rejected" if decision == "rejected" else "reviewed", "progress_percent": 100}
    if status == "submitted":
        return {"status": "submitted", "progress_percent": 90}
    if status == "reviewed":
        return {"status": "completed", "progress_percent": 100}
    if status == "in_progress":
        if experiment.experiment_type.is_calorimetry:
            progress = 40
            if experiment.calorimetry_configuration is not None:
                progress = 50
            if experiment.calorimetry_prediction is not None:
                progress = 60
            if experiment.calorimetry_observations:
                progress = 75
            if experiment.explanation:
                progress = 90
            return {"status": "in_progress", "progress_percent": progress}
        if experiment.experiment_type.is_precision_measurement:
            progress = 40
            if experiment.measurement_prediction is not None:
                progress = 55
            if experiment.measurement_readings:
                progress = 75
            if experiment.explanation:
                progress = 90
            return {"status": "in_progress", "progress_percent": progress}
        prediction = 40
        if experiment.prediction is not None:
            prediction = 55
        if experiment.trials:
            prediction = 75
        if experiment.explanation:
            prediction = 90
        return {"status": "in_progress", "progress_percent": prediction}
    return {"status": status, "progress_percent": 10}


class StudentPortalApplicationService:
    def __init__(self, unit_of_work):
        self._uow = unit_of_work

    # ---------- context ---------- #
    def me(self, ctx):
        uow = self._uow
        if ctx.kind == "account":
            classrooms = _account_classrooms(ctx)
            return {
                "actor_id": str(ctx.actor.actor_id),
                "display_name": ctx.actor.display_name,
                "kind": "account",
                "access_mode": "account",
                "session_title": None,
                "session_status": None,
                "group_name": None,
                "classroom_name": classrooms[0]["name"] if classrooms else None,
                "classrooms": classrooms,
                "joined_classrooms": len(classrooms),
                "attempt_id": None,
            }
        session = _session_for_context(uow, ctx)
        group = _group_for_context(uow, ctx)
        experiment = _latest_attempt(uow, ctx)
        return {
            "actor_id": str(ctx.actor.actor_id),
            "display_name": group.name if group else ctx.actor.display_name,
            "kind": "group",
            "access_mode": session.access_mode.value if session else "shared_device",
            "session_title": session.title if session else None,
            "session_status": session.status.value if session else None,
            "group_name": group.name if group else None,
            "classroom_name": (
                uow.investigation.get_classroom_by_id(session.classroom_id).name
                if session and session.classroom_id else None
            ),
            "classrooms": [],
            "joined_classrooms": 0,
            "attempt_id": str(experiment.experiment_id) if experiment else None,
        }

    # ---------- dashboard ---------- #
    def dashboard(self, ctx):
        uow = self._uow

        if ctx.kind == "account":
            classrooms = _account_classrooms(ctx)
            routes = {item["id"]: item["route"] for item in EXPERIMENT_CATALOG}
            assigned_experiments = [
                {
                    "id": a["experiment_id"],
                    "title": a["experiment_title"],
                    "subject": a["subject"],
                    "grade": a["grade"],
                    "status": "assigned",
                    "progress_percent": 0,
                    "route": routes.get(a["experiment_id"], "/join"),
                    "session_title": a["title"],
                    "classroom_name": a["classroom_name"],
                }
                for a in (
                    _assignment_view(classroom, session)
                    for classroom, session in _assigned_sessions_for_account(uow, ctx)
                )
            ]
            return {
                "kind": "account",
                "student": {
                    "display_name": ctx.actor.display_name,
                    "class_name": classrooms[0]["name"] if classrooms else "No classroom yet",
                    "classroom_name": classrooms[0]["name"] if classrooms else None,
                    "classrooms": classrooms,
                    "joined_classrooms": len(classrooms),
                    "group_name": None,
                    "school_name": "PRITHVI LAB",
                    "session_title": None,
                    "session_status": None,
                    "access_mode": "account",
                    "members": [],
                },
                "counts": {
                    "assigned": len(assigned_experiments),
                    "in_progress": 0,
                    "completed": 0,
                    "pending_submission": 0,
                },
                "assigned_experiments": assigned_experiments,
                "continue_learning": assigned_experiments[0] if assigned_experiments else None,
                "recent_activity": [],
            }

        session = _session_for_context(uow, ctx)
        group = _group_for_context(uow, ctx)
        if session is None or group is None:
            raise NotFoundError("This session is no longer available.")

        experiment = _latest_attempt(uow, ctx)
        review = _latest_review(uow, experiment.experiment_id) if experiment else None
        attempt = _attempt_summary(experiment, review)

        catalog = {item["id"]: item for item in EXPERIMENT_CATALOG}
        exp_meta = catalog.get(session.experiment_key)

        assigned = 1
        completed = 1 if attempt["status"] == "completed" else 0
        in_progress = 1 if attempt["status"] in ("in_progress", "submitted", "returned") else 0
        pending_submission = 1 if attempt["status"] in ("in_progress",) else 0

        recent_activity: list[dict] = []
        if experiment is not None:
            recent_activity.append({
                "kind": "attempt_created" if experiment.status.value == "draft" else "attempt_started",
                "label": f"Investigation '{experiment.title}' started",
                "at": experiment.updated_at.isoformat(),
            })
            if experiment.prediction is not None:
                recent_activity.append({"kind": "prediction_saved", "label": "Prediction committed", "at": experiment.prediction.submitted_at.isoformat()})
            if experiment.explanation:
                recent_activity.append({"kind": "explanation_saved", "label": "Explanation saved", "at": experiment.updated_at.isoformat()})
            if review is not None:
                recent_activity.append({
                    "kind": f"review_{review.decision.value}",
                    "label": f"Teacher decision: {review.decision.value.replace('_', ' ')} — {review.feedback}",
                    "at": review.created_at.isoformat(),
                })
            recent_activity = sorted(recent_activity, key=lambda r: r["at"], reverse=True)[:5]

        members: list[dict] = []
        for membership in (uow.groups.list_memberships(group.group_id) or ()):
            if not membership.is_active:
                continue
            actor = uow.actors.get_by_id(membership.actor_id)
            runner = uow.investigation.get_runner_actor_id(group.group_id)
            if runner is not None and membership.actor_id == runner:
                continue
            members.append({
                "actor_id": str(membership.actor_id),
                "display_name": actor.display_name if actor else "Student",
                "is_leader": membership.role.value == "leader",
            })

        assigned_list = []
        if exp_meta is not None:
            assigned_list.append({
                "id": exp_meta["id"],
                "title": exp_meta["title"],
                "subject": exp_meta["subject"],
                "grade": exp_meta["grade"],
                "status": attempt["status"],
                "progress_percent": attempt["progress_percent"],
                "route": exp_meta["route"],
            })

        classroom_name = (
            uow.investigation.get_classroom_by_id(session.classroom_id).name
            if session.classroom_id else None
        )

        return {
            "kind": "group",
            "student": {
                "display_name": group.name,
                "class_name": classroom_name or "Class",
                "classroom_name": classroom_name or "Class",
                "classrooms": [],
                "joined_classrooms": 0,
                "group_name": group.name,
                "school_name": "PRITHVI LAB",
                "session_title": session.title,
                "session_status": session.status.value,
                "access_mode": session.access_mode.value,
                "members": members,
            },
            "counts": {
                "assigned": assigned,
                "in_progress": in_progress,
                "completed": completed,
                "pending_submission": pending_submission,
            },
            "assigned_experiments": assigned_list,
            "continue_learning": assigned_list[0] if assigned_list else None,
            "recent_activity": recent_activity,
        }

    # ---------- experiments ---------- #
    def list_experiments(self, ctx, subject: str | None, grade: int | None, topic: str | None, search: str | None, assigned_only: bool):
        uow = self._uow
        if ctx.kind == "account":
            assigned_by_key = {
                session.experiment_key: (classroom, session)
                for classroom, session in _assigned_sessions_for_account(uow, ctx)
            }
            items: list[dict] = []
            for item in EXPERIMENT_CATALOG:
                if subject and item["subject"] != subject:
                    continue
                if grade is not None and item["grade"] != grade:
                    continue
                if topic and item["topic"].lower() != topic.lower():
                    continue
                if search:
                    hay = f"{item['title']} {item['description']} {item['topic']} {item['subject']}".lower()
                    if search.lower() not in hay:
                        continue
                is_assigned = item["id"] in assigned_by_key
                if assigned_only and not is_assigned:
                    continue
                if item["status"] == "coming_soon":
                    items.append({**item, "status": "coming_soon", "progress_percent": 0, "is_assigned": False})
                    continue
                items.append({
                    **item,
                    "status": "assigned" if is_assigned else "available",
                    "progress_percent": 0,
                    "is_assigned": is_assigned,
                })
            return items

        session = _session_for_context(uow, ctx)
        assigned_key = session.experiment_key if session else None

        items: list[dict] = []
        for item in EXPERIMENT_CATALOG:
            if subject and item["subject"] != subject:
                continue
            if grade is not None and item["grade"] != grade:
                continue
            if topic and item["topic"].lower() != topic.lower():
                continue
            if search:
                hay = f"{item['title']} {item['description']} {item['topic']} {item['subject']}".lower()
                if search.lower() not in hay:
                    continue
            is_assigned = item["id"] == assigned_key
            if assigned_only and not is_assigned:
                continue
            if item["status"] == "coming_soon":
                items.append({**item, "status": "coming_soon", "progress_percent": 0, "is_assigned": False})
                continue
            status = "assigned" if is_assigned else "available"
            if is_assigned:
                experiment = _latest_attempt(uow, ctx)
                review = _latest_review(uow, experiment.experiment_id) if experiment else None
                attempt = _attempt_summary(experiment, review)
                if attempt["status"] == "completed":
                    status = "completed"
                elif attempt["status"] == "in_progress":
                    status = "in_progress"
                elif attempt["status"] in ("submitted", "returned"):
                    status = attempt["status"]
                progress = attempt["progress_percent"]
            else:
                progress = 0
            items.append({**item, "status": status, "progress_percent": progress, "is_assigned": is_assigned})

        return items

    def get_experiment(self, ctx, experiment_id: str):
        uow = self._uow
        match = next((item for item in EXPERIMENT_CATALOG if item["id"] == experiment_id), None)
        if match is None:
            raise NotFoundError("Experiment not found.")

        if ctx.kind == "account":
            assigned_keys = {
                session.experiment_key
                for _classroom, session in _assigned_sessions_for_account(uow, ctx)
            }
            is_assigned = experiment_id in assigned_keys
            return {
                **match,
                "is_assigned": is_assigned,
                "attempt_status": "not_started" if is_assigned else match.get("status", "available"),
                "progress_percent": 0,
                "attempt_id": None,
                "member_count": 4,
            }

        session = _session_for_context(uow, ctx)
        experiment = _latest_attempt(uow, ctx)
        review = _latest_review(uow, experiment.experiment_id) if experiment else None
        attempt = _attempt_summary(experiment, review) if experiment else {"status": "not_started", "progress_percent": 0}
        is_assigned = session is not None and session.experiment_key == experiment_id

        return {
            **match,
            "is_assigned": is_assigned,
            "attempt_status": attempt["status"] if is_assigned else "not_started",
            "progress_percent": attempt["progress_percent"] if is_assigned else 0,
            "attempt_id": str(experiment.experiment_id) if (is_assigned and experiment) else None,
            "member_count": len(uow.groups.list_memberships(ctx.token.group_id)) if ctx.token.group_id else 0,
        }

    # ---------- assignments ---------- #
    def list_assignments(self, ctx):
        uow = self._uow

        if ctx.kind == "account":
            return [
                _assignment_view(classroom, session)
                for classroom, session in _assigned_sessions_for_account(uow, ctx)
            ]

        session = _session_for_context(uow, ctx)
        if session is None:
            return []

        experiment = _latest_attempt(uow, ctx)
        review = _latest_review(uow, experiment.experiment_id) if experiment else None
        attempt = _attempt_summary(experiment, review)

        return [{
            "id": str(session.session_id),
            "title": session.title,
            "experiment_id": session.experiment_key,
            "experiment_title": next((e["title"] for e in EXPERIMENT_CATALOG if e["id"] == session.experiment_key), session.experiment_key),
            "subject": next((e["subject"] for e in EXPERIMENT_CATALOG if e["id"] == session.experiment_key), "physics"),
            "status": attempt["status"],
            "progress_percent": attempt["progress_percent"],
            "started_at": session.started_at.isoformat() if session.started_at else None,
            "session_status": session.status.value,
            "access_mode": session.access_mode.value,
            "attempt_id": str(experiment.experiment_id) if experiment else None,
            "attempt_status": experiment.status.value if experiment else "not_started",
        }]

    def get_assignment(self, ctx, assignment_id: str):
        uow = self._uow

        if ctx.kind == "account":
            for classroom, session in _assigned_sessions_for_account(uow, ctx):
                if str(session.session_id) == assignment_id:
                    view = _assignment_view(classroom, session)
                    view.update({
                        "attempt_id": None,
                        "attempt_status": "not_started",
                        "review_decision": None,
                        "review_feedback": None,
                        "review_reviewed_revision": None,
                        "review_at": None,
                    })
                    return view
            raise NotFoundError("Assignment not found or not authorised.")

        session = _session_for_context(uow, ctx)
        if session is None or str(session.session_id) != assignment_id:
            raise NotFoundError("Assignment not found or not authorised.")

        experiment = _latest_attempt(uow, ctx)
        review = _latest_review(uow, experiment.experiment_id) if experiment else None
        attempt = _attempt_summary(experiment, review)

        return {
            "id": str(session.session_id),
            "title": session.title,
            "experiment_id": session.experiment_key,
            "experiment_title": next((e["title"] for e in EXPERIMENT_CATALOG if e["id"] == session.experiment_key), session.experiment_key),
            "subject": next((e["subject"] for e in EXPERIMENT_CATALOG if e["id"] == session.experiment_key), "physics"),
            "status": attempt["status"],
            "progress_percent": attempt["progress_percent"],
            "started_at": session.started_at.isoformat() if session.started_at else None,
            "session_status": session.status.value,
            "access_mode": session.access_mode.value,
            "attempt_id": str(experiment.experiment_id) if experiment else None,
            "attempt_status": experiment.status.value if experiment else "not_started",
            "review_decision": review.decision.value if review else None,
            "review_feedback": review.feedback if review else None,
            "review_reviewed_revision": review.reviewed_revision_number if review else None,
            "review_at": review.created_at.isoformat() if review else None,
        }

    # ---------- progress ---------- #
    def progress(self, ctx):
        uow = self._uow

        if ctx.kind == "account":
            assigned = _assigned_sessions_for_account(uow, ctx)
            return {
                "kind": "account",
                "assigned_total": len(assigned),
                "completed": 0,
                "in_progress": 0,
                "awaiting_review": 0,
                "returned": 0,
                "history": [],
                "revision_number": None,
                "group_name": None,
                "classrooms": _account_classrooms(ctx),
            }

        session = _session_for_context(uow, ctx)
        if session is None:
            raise NotFoundError("No active class session found.")

        # Collect attempts across this classroom for this student's groups.
        groups_in_classroom = [g for g in uow.groups.list_by_session(session.session_id) if g.status is GroupStatus.ACTIVE]
        # Include only groups whose memberships include an actor of this runner... representatives: use current group.
        attempt = _latest_attempt(uow, ctx)
        review = _latest_review(uow, attempt.experiment_id) if attempt else None
        current = _attempt_summary(attempt, review)

        history = []
        if attempt is not None:
            history.append({
                "session_id": str(session.session_id),
                "session_title": session.title,
                "experiment_title": next((e["title"] for e in EXPERIMENT_CATALOG if e["id"] == session.experiment_key), session.experiment_key),
                "attempt_id": str(attempt.experiment_id),
                "status": attempt.status.value,
                "revision_number": attempt.revision_number,
                "updated_at": attempt.updated_at.isoformat(),
                "review_decision": review.decision.value if review else None,
                "review_feedback": review.feedback if review else None,
            })

        completed = 1 if current["status"] == "completed" else 0
        awaiting = 1 if current["status"] in ("submitted", "returned") else 0
        in_progress = 1 if current["status"] == "in_progress" else 0
        returned = 1 if current["status"] == "returned" else 0

        return {
            "assigned_total": 1,
            "completed": completed,
            "in_progress": in_progress,
            "awaiting_review": awaiting,
            "returned": returned,
            "history": history,
            "revision_number": attempt.revision_number if attempt else None,
            "group_name": _group_for_context(uow, ctx).name if _group_for_context(uow, ctx) else None,
        }

    # ---------- resources ---------- #
    def list_resources(self, ctx, subject: str | None, grade: int | None, search: str | None):
        items = RESOURCES
        if subject:
            items = [r for r in items if r["subject"] == subject]
        if grade is not None:
            items = [r for r in items if r["grade"] == grade]
        if search:
            low = search.lower()
            items = [
                r for r in items
                if low in f"{r['title']} {r['description']} {r['subject']} {r['type']}".lower()
            ]
        return [{**r, "href": r["href"]} for r in items]
