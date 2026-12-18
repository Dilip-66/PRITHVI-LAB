"""Seed the Shared Equipment Resource Network with demo data.

DEMONSTRATION DATA ONLY — every kit seeded here is flagged is_demo=TRUE
in the database and the UI shows a DEMO badge. Nothing here represents
verified real-world inventory.

Repeatable: run with --reset to delete the demo seed and re-create it.
Safe: refuses to run outside the development environment.

Run:
    .venv/bin/python scripts/seed_equipment.py [--reset]
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID, uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings  # noqa: E402
import psycopg  # noqa: E402

DEMO_SCHOOL = "Demo STEM Senior School — Bengaluru"
DEMO_CLUSTER = "Bengaluru Cluster"
HUB_A = "Bengaluru Hub A"
HUB_B = "Bengaluru Hub B"
ACTOR_HUB_OPERATOR = "Rahul Kumar"
ACTOR_HUB_MANAGER = "Meera Iyer"
# Pre-existing dev actors:
PRIYA_NAIR_ID = UUID("638d10df-0ebc-4ffd-8a43-9d9c38a88acd")   # teacher dev actor (school admin)
GNANESH_MV_ID = UUID("d898c4d0-5c14-4de1-add0-780c90d4aee7")   # real teacher account (school teacher)

NOW = datetime(2026, 11, 18, 9, 0, tzinfo=timezone.utc)

KITS = [
    {
        "code": "KIT-PHY-001", "catalogue": "simple-pendulum-kit", "name": "Simple Pendulum Kit",
        "subject": "physics", "grades": (8, 10), "hub": "A",
        "experiments": ["simple-pendulum"],
        "tags": ["pendulum", "mechanics", "gravity"],
        "description": "Complete bench for the Simple Pendulum investigation — matched bob set, strings, retort stands and timing gear.",
        "safety": ["Release angle below 15°", "Clamp the stand before release", "Keep the swing path clear"],
        "instructions": ["Tie the bob so it swings from one point", "Measure pivot-to-bob-centre length", "Time 20 oscillations"],
        "components": [
            ("bob-set", "Pendulum bob set (3 masses)", 1, 1, True),
            ("string-roll", "Braided string roll (5 m)", 1, 1, False),
            ("stand-clamp", "Retort stand with clamp", 2, 2, True),
            ("metre-scale", "Metre scale", 2, 2, False),
            ("stopwatch", "Digital stopwatch", 2, 2, False),
            ("angle-card", "Release angle guide card", 1, 1, False),
        ],
        "condition": "good", "inspection": "passed",
    },
    {
        "code": "KIT-PHY-002", "catalogue": "simple-pendulum-kit", "name": "Simple Pendulum Kit",
        "subject": "physics", "grades": (8, 10), "hub": "B",
        "experiments": ["simple-pendulum"],
        "tags": ["pendulum", "mechanics"],
        "description": "Simple Pendulum Kit at Bengaluru Hub B — twin of KIT-PHY-001 for parallel bookings.",
        "safety": ["Release angle below 15°", "Clamp the stand before release"],
        "instructions": ["Tie the bob so it swings from one point", "Measure pivot-to-bob-centre length", "Time 20 oscillations"],
        "components": [
            ("bob-set", "Pendulum bob set (3 masses)", 1, 1, True),
            ("string-roll", "Braided string roll (5 m)", 1, 1, False),
            ("stand-clamp", "Retort stand with clamp", 2, 2, True),
            ("metre-scale", "Metre scale", 2, 2, False),
            ("stopwatch", "Digital stopwatch", 2, 2, False),
        ],
        "condition": "good", "inspection": "passed",
    },
    {
        "code": "KIT-PHY-003", "catalogue": "vernier-calipers-kit", "name": "Vernier Calipers Kit",
        "subject": "physics", "grades": (9, 10), "hub": "A",
        "experiments": ["vernier-micrometer"],
        "tags": ["vernier", "metrology", "measurement"],
        "description": "Vernier calipers workbench — precision measurement of diameters and lengths with zero-error practice.",
        "safety": ["Handle jaw edges with care — they are honed", "Zero the instrument before measuring"],
        "instructions": ["Lock the slider", "Read main scale then vernier coincidence", "Compute least count before measuring"],
        "components": [
            ("vernier-2dc", "Vernier caliper 0.02 mm", 6, 6, False),
            ("micrometer-01", "Micrometer screw gauge 0.01 mm", 4, 4, False),
            ("cylinder-set", "Calibrated cylinder set", 8, 8, False),
            ("ribbon-measure", "Circumference ribbon", 2, 2, False),
            ("zero-error-card", "Zero error practice card", 1, 1, False),
        ],
        "condition": "good", "inspection": "passed",
    },
    {
        "code": "KIT-PHY-004", "catalogue": "screw-gauge-kit", "name": "Screw Gauge Kit",
        "subject": "physics", "grades": (9, 11), "hub": "A",
        "experiments": ["vernier-micrometer"],
        "tags": ["screw gauge", "micrometer", "metrology"],
        "description": "Screw gauge workbench for wire diameter and sheet thickness with least-count drills.",
        "safety": ["Do not overtighten the ratchet", "Keep anvil faces clean"],
        "instructions": ["Check zero error", "Use ratchet for the final contact", "Read sleeve then thimble"],
        "components": [
            ("micrometer-01", "Micrometer screw gauge 0.01 mm", 8, 8, False),
            ("wire-samples", "Wire diameter samples", 12, 12, False),
            ("sheet-samples", "Sheet thickness samples", 8, 8, False),
            ("cleaning-kit", "Anvil cleaning cloth + brush", 1, 1, False),
        ],
        "condition": "good", "inspection": "passed",
    },
    {
        "code": "KIT-PHY-005", "catalogue": "basic-electricity-kit", "name": "Basic Electricity Kit",
        "subject": "physics", "grades": (8, 10), "hub": "A",
        "experiments": ["ohms-law"],
        "tags": ["electricity", "circuits", "ohm"],
        "description": "Series and parallel circuit workbench with low-voltage DC supply, resistors and meters.",
        "safety": ["Low-voltage DC only (max 12 V)", "Insulated leads only", "Disconnect before changing the circuit"],
        "instructions": ["Build the series circuit first", "Measure V and I across each resistor", "Compute R and verify the I–V line"],
        "components": [
            ("dc-supply-12v", "DC power supply 12 V", 4, 4, True),
            ("resistor-set", "Resistor set (10 Ω – 1 kΩ)", 40, 38, False),
            ("voltmeter", "Digital voltmeter", 4, 4, False),
            ("ammeter", "Digital ammeter", 4, 4, False),
            ("breadboard", "Breadboard", 8, 8, False),
            ("leads-insulated", "Insulated connecting leads", 3, 1, True),
            ("switch-spst", "SPST key switch", 4, 4, False),
        ],
        "condition": "fair", "inspection": "passed",
    },
    {
        "code": "KIT-PHY-006", "catalogue": "reflection-refraction-kit", "name": "Reflection & Refraction Kit",
        "subject": "physics", "grades": (8, 10), "hub": "B",
        "experiments": ["reflection-refraction"],
        "tags": ["optics", "reflection", "refraction"],
        "description": "Plane mirror, glass slab and prism workbench — laws of reflection and refraction with ray tracing.",
        "safety": ["Do not stare into laser pointers", "Handle glass components over the tray"],
        "instructions": ["Trace the incident and reflected rays", "Measure angles from the normal", "Repeat for the refracting slab"],
        "components": [
            ("plane-mirror", "Plane mirror with holder", 6, 6, False),
            ("glass-slab", "Rectangular glass slab", 6, 6, False),
            ("prism", "Equilateral prism", 4, 4, False),
            ("ray-box", "Ray box with slits", 4, 4, True),
            ("protractor-disc", "Protractor disc", 6, 6, False),
        ],
        "condition": "good", "inspection": "passed",
    },
    {
        "code": "KIT-CHM-001", "catalogue": "acid-base-titration-kit", "name": "Acid–Base Titration Kit",
        "subject": "chemistry", "grades": (9, 12), "hub": "A",
        "experiments": ["acid-base"],
        "tags": ["titration", "acids", "bases"],
        "description": "Complete titration workbench — burettes, pipettes, flasks, indicators and standardized NaOH.",
        "safety": ["Goggles and gloves at all times", "Rinse spills immediately", "Never pipette by mouth"],
        "instructions": ["Standardize the burette", "Pipette the acid into the flask", "Titrate to the end point"],
        "components": [
            ("burette-50", "Burette 50 mL with stand", 4, 4, True),
            ("pipette-25", "Pipette 25 mL", 6, 6, False),
            ("conical-flask", "Conical flask 250 mL", 6, 6, False),
            ("naoh-std", "Standardized NaOH (1 M, 1 L)", 2, 2, True),
            ("phenolphthalein", "Phenolphthalein indicator", 1, 1, True),
            ("goggles", "Safety goggles", 8, 8, True),
            ("gloves", "Nitrile gloves (box)", 1, 1, True),
        ],
        "condition": "good", "inspection": "passed",
    },
    {
        "code": "KIT-CHM-002", "catalogue": "conservation-of-mass-kit", "name": "Conservation of Mass Kit",
        "subject": "chemistry", "grades": (8, 10), "hub": "A",
        "experiments": ["conservation-of-mass"],
        "tags": ["conservation", "mass", "reactions"],
        "description": "Closed-system reaction kit — precipitate and gas-evolution reactions weighed before and after.",
        "safety": ["Goggles at all times", "Handle barium chloride with care", "Dispose of precipitates as instructed"],
        "instructions": ["Weigh the closed system", "Mix the reactants", "Re-weigh and explain the result"],
        "components": [
            ("balance-01", "Digital balance 0.01 g", 2, 2, False),
            ("conical-flask", "Conical flask 250 mL", 4, 4, False),
            ("bacl2", "Barium chloride (100 g)", 1, 1, True),
            ("na2so4", "Sodium sulfate (100 g)", 1, 1, False),
            ("goggles", "Safety goggles", 4, 4, True),
        ],
        "condition": "good", "inspection": "pending",
    },
    {
        "code": "KIT-CHM-003", "catalogue": "separation-techniques-kit", "name": "Separation Techniques Kit",
        "subject": "chemistry", "grades": (8, 9), "hub": "B",
        "experiments": ["separation-techniques"],
        "tags": ["filtration", "separation", "mixtures"],
        "description": "Filtration, evaporation, crystallisation and decanting workbench.",
        "safety": ["Hot plates stay on the mat", "Handle glassware with dry hands"],
        "instructions": ["Choose the technique for the mixture", "Filter and wash the residue", "Evaporate and crystallise"],
        "components": [
            ("filter-funnel", "Filter funnels", 6, 6, False),
            ("filter-paper", "Filter paper (pack)", 2, 2, False),
            ("evaporating-dish", "Evaporating dishes", 6, 6, False),
            ("hot-plate", "Hot plate", 2, 2, True),
            ("beaker-set", "Beaker set 250/500 mL", 8, 8, False),
        ],
        "condition": "good", "inspection": "passed",
    },
    {
        "code": "KIT-MTH-001", "catalogue": "geometry-investigation-kit", "name": "Geometry Investigation Kit",
        "subject": "mathematics", "grades": (8, 10), "hub": "A",
        "experiments": ["geometry-investigation"],
        "tags": ["geometry", "measurement", "angles"],
        "description": "Geometry bench — polygon tiles, angle measurers, mirrors and construction sets.",
        "safety": ["No safety hazards — keep tiles contained"],
        "instructions": ["Tile the polygon", "Measure interior angles", "Conjecture and test the sum rule"],
        "components": [
            ("polygon-tiles", "Polygon tiles (160 pc)", 1, 1, False),
            ("angle-measurer", "Angle measurers", 10, 10, False),
            ("mirror-pair", "Geometry mirrors", 8, 8, False),
            ("compass-set", "Compass sets", 6, 6, False),
            ("protractor", "Protractors", 10, 10, False),
        ],
        "condition": "new", "inspection": "passed",
    },
    {
        "code": "KIT-MTH-002", "catalogue": "coordinate-geometry-kit", "name": "Coordinate Geometry Kit",
        "subject": "mathematics", "grades": (9, 10), "hub": "A",
        "experiments": ["bisection-method-root-convergence", "coordinate-geometry"],
        "tags": ["coordinates", "graphs", "functions"],
        "description": "Graphing bench — coordinate grids, plotting tools and function tables for convergence studies.",
        "safety": ["No safety hazards"],
        "instructions": ["Plot the function points", "Identify the root interval", "Halve the interval and tabulate"],
        "components": [
            ("grid-boards", "Magnetic coordinate grid boards", 6, 6, False),
            ("plot-markers", "Magnetic plot markers", 30, 30, False),
            ("function-cards", "Function cards deck", 1, 1, False),
            ("graph-sheets", "Graph sheets (pack)", 4, 4, False),
        ],
        "condition": "good", "inspection": "passed",
    },
]


def reset_demo(cur) -> None:
    cur.execute("SELECT hub_id FROM public.equipment_hubs WHERE name IN (%s, %s)", (HUB_A, HUB_B))
    hub_ids = [r[0] for r in cur.fetchall()]
    cur.execute("SELECT kit_id FROM public.equipment_kits WHERE is_demo")
    kit_ids = [r[0] for r in cur.fetchall()]
    cur.execute("SELECT school_id FROM public.schools WHERE name = %s", (DEMO_SCHOOL,))
    school_ids = [r[0] for r in cur.fetchall()]

    if kit_ids:
        cur.execute("DELETE FROM public.kit_inventory_events WHERE kit_id = ANY(%s)", (kit_ids,))
        cur.execute("DELETE FROM public.equipment_notifications WHERE kit_id = ANY(%s)", (kit_ids,))
        cur.execute("""
            DELETE FROM public.equipment_bookings
             WHERE kit_id = ANY(%s)
        """, (kit_ids,))
        cur.execute("DELETE FROM public.equipment_kits WHERE kit_id = ANY(%s)", (kit_ids,))
    if school_ids:
        cur.execute("DELETE FROM public.school_memberships WHERE school_id = ANY(%s)", (school_ids,))
        cur.execute("DELETE FROM public.school_locations WHERE school_id = ANY(%s)", (school_ids,))
        cur.execute("DELETE FROM public.schools WHERE school_id = ANY(%s)", (school_ids,))
    if hub_ids:
        cur.execute("DELETE FROM public.hub_memberships WHERE hub_id = ANY(%s)", (hub_ids,))
        cur.execute("DELETE FROM public.equipment_hubs WHERE hub_id = ANY(%s)", (hub_ids,))
    cur.execute("DELETE FROM public.hub_clusters WHERE name = %s", (DEMO_CLUSTER,))
    cur.execute(
        "DELETE FROM public.actors WHERE display_name IN (%s, %s) AND user_id IS NULL",
        (ACTOR_HUB_OPERATOR, ACTOR_HUB_MANAGER),
    )


def main() -> int:
    settings = get_settings()
    if settings.ENVIRONMENT.lower() == "production":
        print("Refusing to seed the equipment network in production.", file=sys.stderr)
        return 1

    reset = "--reset" in sys.argv

    with psycopg.connect(settings.DATABASE_URL, connect_timeout=15) as conn:
        with conn.cursor() as cur:
            if reset:
                print("Resetting demo seed…")
                reset_demo(cur)
                conn.commit()

            cur.execute("SELECT count(*) FROM public.equipment_kits WHERE is_demo")
            if cur.fetchone()[0] > 0:
                print("Demo seed already present. Use --reset to re-create it.")
                return 0

            # ---------- cluster + hubs ---------- #
            cluster_id = uuid4()
            cur.execute(
                "INSERT INTO public.hub_clusters (cluster_id, name, region) VALUES (%s, %s, %s)",
                (cluster_id, DEMO_CLUSTER, "South India"),
            )
            hub_a_id, hub_b_id = uuid4(), uuid4()
            cur.execute(
                "INSERT INTO public.equipment_hubs (hub_id, cluster_id, name, address) VALUES (%s, %s, %s, %s)",
                (hub_a_id, cluster_id, HUB_A, json.dumps({"line1": "14, Cunningham Road", "city": "Bengaluru", "region": "Karnataka", "pin": "560052"})),
            )
            cur.execute(
                "INSERT INTO public.equipment_hubs (hub_id, cluster_id, name, address) VALUES (%s, %s, %s, %s)",
                (hub_b_id, cluster_id, HUB_B, json.dumps({"line1": "88, 80 Feet Road", "city": "Bengaluru", "region": "Karnataka", "pin": "560037"})),
            )

            # ---------- demo school ---------- #
            school_id = uuid4()
            cur.execute(
                "INSERT INTO public.schools (school_id, cluster_id, name, address) VALUES (%s, %s, %s, %s)",
                (school_id, cluster_id, DEMO_SCHOOL, json.dumps({"line1": "21, Palace Road", "city": "Bengaluru", "region": "Karnataka", "pin": "560001"})),
            )
            location_id = uuid4()
            cur.execute(
                "INSERT INTO public.school_locations (location_id, school_id, label, address, is_default) VALUES (%s, %s, %s, %s, TRUE)",
                (location_id, school_id, "Science wing — ground floor store room", json.dumps({"line1": "21, Palace Road", "city": "Bengaluru", "pin": "560001"})),
            )

            # ---------- hub actors (non-login demo staff) ---------- #
            operator_id, manager_id = uuid4(), uuid4()
            cur.execute(
                "INSERT INTO public.actors (actor_id, actor_type, display_name, status, user_id) VALUES (%s, 'teacher', %s, 'active', NULL)",
                (operator_id, ACTOR_HUB_OPERATOR),
            )
            cur.execute(
                "INSERT INTO public.actors (actor_id, actor_type, display_name, status, user_id) VALUES (%s, 'teacher', %s, 'active', NULL)",
                (manager_id, ACTOR_HUB_MANAGER),
            )
            # Hub memberships: operator+manager for Hub A; operator for Hub B.
            cur.execute(
                "INSERT INTO public.hub_memberships (hub_id, actor_id, role, status) VALUES (%s, %s, 'operator', 'active'), (%s, %s, 'manager', 'active'), (%s, %s, 'operator', 'active')",
                (hub_a_id, operator_id, hub_a_id, manager_id, hub_b_id, operator_id),
            )
            # School memberships: Priya (dev teacher) as ADMIN, Gnanesh (real account) as TEACHER.
            cur.execute(
                "INSERT INTO public.school_memberships (school_id, actor_id, role, status) VALUES (%s, %s, 'admin', 'active'), (%s, %s, 'teacher', 'active')",
                (school_id, PRIYA_NAIR_ID, school_id, GNANESH_MV_ID),
            )

            # ---------- kits + components + inspections ---------- #
            kit_ids: dict[str, UUID] = {}
            for spec in KITS:
                kit_id = uuid4()
                kit_ids[spec["code"]] = kit_id
                hub_id = hub_a_id if spec["hub"] == "A" else hub_b_id
                grade_min, grade_max = spec["grades"]
                cur.execute(
                    """
                    INSERT INTO public.equipment_kits (
                        kit_id, kit_code, catalogue_code, name, description, subject,
                        grade_min, grade_max, supported_experiments, safety_requirements,
                        operating_instructions, tags, hub_id, condition, inspection_status,
                        operational_status, next_available_at, is_demo
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'active', %s, TRUE)
                    """,
                    (
                        kit_id, spec["code"], spec["catalogue"], spec["name"], spec["description"], spec["subject"],
                        grade_min, grade_max,
                        json.dumps(spec["experiments"]),
                        json.dumps(spec["safety"]),
                        json.dumps(spec["instructions"]),
                        json.dumps(spec["tags"]),
                        hub_id, spec["condition"], spec["inspection"],
                        NOW + timedelta(days=1),
                    ),
                )
                for code, name, expected, present, critical in spec["components"]:
                    cur.execute(
                        """
                        INSERT INTO public.equipment_components (
                            kit_id, component_code, name, quantity_expected, quantity_present,
                            condition, is_safety_critical
                        )
                        VALUES (%s, %s, %s, %s, %s, 'good', %s)
                        """,
                        (kit_id, code, name, expected, present, critical),
                    )
                if spec["inspection"] == "passed":
                    cur.execute(
                        """
                        INSERT INTO public.kit_inspections (
                            kit_id, inspector_id, inspection_type, outcome, checklist, cleaning_status, inspected_at
                        )
                        VALUES (%s, %s, 'periodic', 'passed', %s, 'clean', %s)
                        """,
                        (
                            kit_id, operator_id,
                            json.dumps([{"label": "All components present", "ok": True}, {"label": "Safety check passed", "ok": True}]),
                            NOW - timedelta(days=14),
                        ),
                    )

            conn.commit()
            print(f"Seeded {len(KITS)} demo kits across {HUB_A} and {HUB_B}.")
            print(f"Demo school: {DEMO_SCHOOL}")
            print(f"Hub A operators: {ACTOR_HUB_OPERATOR} (operator), {ACTOR_HUB_MANAGER} (manager)")
            print(f"School members: Priya Nair (admin, dev), Gnanesh M V (teacher, real account)")

            # ---------- seed one completed historical booking (backdated SQL fixture) ---------- #
            # The application service rightly refuses bookings in the past, so history is
            # seeded deterministically with consistent backdated rows.
            booking_id = uuid4()
            start = NOW - timedelta(days=13)
            end = NOW - timedelta(days=10)
            vernier_kit = kit_ids["KIT-PHY-003"]
            reference = "BK-DEMO01"
            steps = [
                (None, "requested", PRIYA_NAIR_ID, "admin", start),
                ("requested", "approved", operator_id, "hub_operator", start + timedelta(hours=3)),
                ("approved", "preparing", operator_id, "hub_operator", start + timedelta(hours=6)),
                ("preparing", "ready_for_collection", operator_id, "hub_operator", start + timedelta(hours=8)),
                ("ready_for_collection", "dispatched", operator_id, "hub_operator", start + timedelta(hours=9)),
                ("dispatched", "received", PRIYA_NAIR_ID, "admin", start + timedelta(days=1)),
                ("received", "in_use", PRIYA_NAIR_ID, "admin", start + timedelta(days=1, hours=2)),
                ("in_use", "return_requested", PRIYA_NAIR_ID, "admin", end - timedelta(hours=4)),
                ("return_requested", "returned", operator_id, "hub_operator", end + timedelta(days=1)),
                ("returned", "inspection_pending", operator_id, "hub_operator", end + timedelta(days=1, hours=1)),
                ("inspection_pending", "completed", operator_id, "hub_operator", end + timedelta(days=1, hours=3)),
            ]
            cur.execute(
                """
                INSERT INTO public.equipment_bookings (
                    booking_id, booking_reference, kit_id, school_id, requested_by,
                    assigned_teacher_id, experiment_id, purpose,
                    start_at, end_at, groups_count, delivery_method,
                    contact_person, safety_acknowledged, status, version,
                    created_at, updated_at
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, TRUE, 'completed', %s, %s, %s)
                """,
                (
                    booking_id, reference, vernier_kit, school_id, PRIYA_NAIR_ID,
                    PRIYA_NAIR_ID, "vernier-micrometer", "Unit 3 practicals — metrology",
                    start, end, 4, "collection",
                    "Priya Nair", len(steps),
                    start, end + timedelta(days=1, hours=3),
                ),
            )
            for previous, new, actor, role, at in steps:
                cur.execute(
                    """
                    INSERT INTO public.equipment_booking_events (
                        booking_id, actor_id, actor_role, previous_status, new_status, created_at
                    )
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (booking_id, actor, role, previous, new, at),
                )
            cur.execute(
                """
                INSERT INTO public.kit_preparation_records (
                    kit_id, booking_id, prepared_by, checklist, outcome, notes, created_at
                )
                VALUES (%s, %s, %s, %s, 'passed', %s, %s)
                """,
                (
                    vernier_kit, booking_id, operator_id,
                    json.dumps([
                        {"label": "All components present", "ok": True},
                        {"label": "Instruments calibrated", "ok": True},
                        {"label": "Case cleaned", "ok": True},
                    ]),
                    "Calipers calibrated, cases wiped.",
                    start + timedelta(hours=8),
                ),
            )
            cur.execute(
                """
                INSERT INTO public.equipment_dispatches (
                    booking_id, kit_id, dispatched_by, method, dispatched_at
                )
                VALUES (%s, %s, %s, 'collection', %s)
                """,
                (booking_id, vernier_kit, operator_id, start + timedelta(hours=9)),
            )
            cur.execute(
                """
                INSERT INTO public.equipment_returns (
                    booking_id, kit_id, requested_by, receipt_method, issues_reported,
                    requested_at, received_by, received_at, created_at, updated_at
                )
                VALUES (%s, %s, %s, 'drop_off', %s, %s, %s, %s, %s, %s)
                """,
                (
                    booking_id, vernier_kit, PRIYA_NAIR_ID,
                    "One ribbon measure slightly worn — noted, no damage.",
                    end - timedelta(hours=4), operator_id, end + timedelta(days=1),
                    end - timedelta(hours=4), end + timedelta(days=1),
                ),
            )
            cur.execute(
                """
                INSERT INTO public.kit_inspections (
                    kit_id, booking_id, inspector_id, inspection_type, outcome,
                    checklist, cleaning_status, inspected_at
                )
                VALUES (%s, %s, %s, 'return', 'passed', %s, 'clean', %s)
                """,
                (
                    vernier_kit, booking_id, operator_id,
                    json.dumps([{"label": "All components returned", "ok": True}, {"label": "Calipers zeroed", "ok": True}]),
                    end + timedelta(days=1, hours=3),
                ),
            )
            cur.execute(
                """
                INSERT INTO public.kit_inventory_events (kit_id, actor_id, event_type, details, created_at)
                VALUES
                    (%s, %s, 'booking_requested', %s, %s),
                    (%s, %s, 'dispatched', %s, %s),
                    (%s, %s, 'returned', %s, %s),
                    (%s, %s, 'inspection_passed', %s, %s)
                """,
                (
                    vernier_kit, PRIYA_NAIR_ID, json.dumps({"booking_reference": reference}), start,
                    vernier_kit, operator_id, json.dumps({"booking_reference": reference, "method": "collection"}), start + timedelta(hours=9),
                    vernier_kit, operator_id, json.dumps({"booking_reference": reference}), end + timedelta(days=1),
                    vernier_kit, operator_id, json.dumps({"booking_reference": reference}), end + timedelta(days=1, hours=3),
                ),
            )
            conn.commit()
            print("Seeded completed demo booking BK-DEMO01 (Vernier Calipers Kit).")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
