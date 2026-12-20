"""PDF and CSV export services for PRITHVI LAB reports."""

import csv
import io
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors


def export_student_experiment_csv(experiment_data: dict) -> bytes:
    """Export student experiment data as CSV bytes."""
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(["PRITHVI LAB Student Experiment Report"])
    writer.writerow(["Experiment ID", experiment_data.get("experiment_id", "")])
    writer.writerow(["Session ID", experiment_data.get("session_id", "")])
    writer.writerow(["Session Title", experiment_data.get("session_title", "")])
    writer.writerow(["Experiment Type", experiment_data.get("experiment_type", "")])
    writer.writerow(["Status", experiment_data.get("status", "")])
    writer.writerow(["Submitted At", experiment_data.get("submitted_at", "")])
    writer.writerow(["", ""])

    # Configuration
    config = experiment_data.get("configuration")
    if config:
        writer.writerow(["Configuration Type", type(config).__name__ if config else ""])
        writer.writerow(["", ""])

    # Prediction
    prediction = experiment_data.get("prediction")
    if prediction:
        predicted_value = str(prediction.get("predicted_period_s", prediction.get("predicted_value_mm", "")))
        writer.writerow(["Prediction Submitted At", prediction.get("submitted_at", "")])
        writer.writerow(["Predicted Value", predicted_value])
        writer.writerow(["Explanation", prediction.get("explanation", "")])
        conf = prediction.get("confidence")
        writer.writerow(["Confidence", str(conf) if conf is not None else ""])
        writer.writerow(["", ""])

    # Theory
    theory = experiment_data.get("theory")
    if theory:
        writer.writerow(["Theory Model", theory.get("model_name", "")])
        writer.writerow(["Theory Version", theory.get("model_version", "")])
        writer.writerow(["Theoretical Period (s)", theory.get("theoretical_period_s", "")])
        assumptions = theory.get("assumptions", [])
        if assumptions:
            writer.writerow(["Assumptions", "; ".join(assumptions)])
        writer.writerow(["", ""])

    # Simulation
    simulation = experiment_data.get("simulation")
    if simulation:
        writer.writerow(["Simulation Version", simulation.get("simulation_version", "")])
        writer.writerow(["Simulated Period (s)", simulation.get("simulated_period_s", "")])
        writer.writerow(["Observation Count", str(len(simulation.get("observations", [])))])
        writer.writerow(["", ""])

    # Trials
    trials = experiment_data.get("trials", [])
    if trials:
        writer.writerow(["Trial Evidence"])
        writer.writerow(["Trial #", "Entered Length (mm)", "Length Unit", "Entered Time (s)", "Time Unit",
                         "Oscillations Count", "Calculated Period (s)", "Status", "Issue Note"])
        for trial in trials:
            writer.writerow([
                str(trial.get("trial_number", "")),
                str(trial.get("entered_length", "")),
                trial.get("length_unit", ""),
                str(trial.get("entered_time", "")),
                trial.get("time_unit", ""),
                str(trial.get("oscillations_count", "")),
                str(trial.get("calculated_period_s", "")),
                trial.get("status", ""),
                trial.get("issue_note", "") or "",
            ])
        writer.writerow(["", ""])

    # Measurement readings
    measurement = experiment_data.get("measurement")
    if measurement and measurement.get("readings"):
        writer.writerow(["Measurement Readings"])
        writer.writerow(["Trial #", "Main Scale (mm)", "Scale Div.", "Observed (mm)", "Zero Error (mm)",
                         "Corrected (mm)", "Status", "Note"])
        for reading in measurement.get("readings", []):
            writer.writerow([
                str(reading.get("trial_number", "")),
                str(reading.get("main_scale_reading_mm", "")),
                str(reading.get("scale_division", "")),
                str(reading.get("observed_mm", "")),
                str(reading.get("zero_error_mm", "")),
                str(reading.get("corrected_mm", "")),
                reading.get("status", ""),
                reading.get("note", "") or "",
            ])
        writer.writerow(["", ""])

    # Calorimetry
    calorimetry = experiment_data.get("calorimetry")
    if calorimetry:
        writer.writerow(["Calorimetry Configuration"])
        config = calorimetry.get("configuration", {})
        if config:
            writer.writerow(["Solution Mass (g)", config.get("solution_mass_g", "")])
            writer.writerow(["Specific Heat Capacity (J/gK)", config.get("specific_heat_capacity_j_g_k", "")])
            writer.writerow(["Acid Concentration (mol/L)", config.get("acid_concentration_mol_l", "")])
            writer.writerow(["Acid Volume (mL)", config.get("acid_volume_ml", "")])
            writer.writerow(["Base Concentration (mol/L)", config.get("base_concentration_mol_l", "")])
            writer.writerow(["Base Volume (mL)", config.get("base_volume_ml", "")])
            writer.writerow(["Limiting Reagent", config.get("limiting_reagent", "")])
            writer.writerow(["Moles Neutralized (mol)", config.get("moles_neutralized_mol", "")])
            writer.writerow(["", ""])

        observations = calorimetry.get("observations", [])
        if observations:
            writer.writerow(["Calorimetry Observations"])
            for obs in observations:
                writer.writerow([
                    f"Trial {obs.get('trial_number', '')}",
                    f"Initial Temp (C): {obs.get('initial_temperature_c', '')}",
                    f"Final Temp (C): {obs.get('final_temperature_c', '')}",
                    f"DT (C): {obs.get('delta_t_c', '')}",
                    obs.get('status', '') or '',
                ])
        writer.writerow(["", ""])

    # Bisection
    bisection = experiment_data.get("bisection")
    if bisection:
        writer.writerow(["Bisection Results"])
        writer.writerow(["Root", bisection.get("root", "")])
        writer.writerow(["Residual", bisection.get("residual", "")])
        writer.writerow(["Absolute Residual", bisection.get("absolute_residual", "")])
        writer.writerow(["Converged", "Yes" if bisection.get("converged") else "No"])
        writer.writerow(["Convergence Status", bisection.get("convergence_status", "")])
        writer.writerow(["Termination Reason", bisection.get("termination_reason", "")])
        writer.writerow(["Iterations Used", str(bisection.get("iterations_used", ""))])
        writer.writerow(["Error Estimate", bisection.get("error_estimate", "")])
        writer.writerow(["Final Interval Width", bisection.get("final_interval_width", "")])
        writer.writerow(["Prediction Absolute Error", bisection.get("prediction_absolute_error", "")])

    return output.getvalue().encode("utf-8")


def export_student_experiment_pdf(experiment_data: dict) -> bytes:
    """Export student experiment data as PDF bytes using reportlab."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=0.5*inch, bottomMargin=0.5*inch,
                            leftMargin=0.5*inch, rightMargin=0.5*inch)
    styles = getSampleStyleSheet()
    elements = []

    # Title
    title_style = ParagraphStyle('CustomTitle', parent=styles['Title'], fontSize=16, spaceAfter=12)
    elements.append(Paragraph("PRITHVI LAB Student Experiment Report", title_style))
    elements.append(Spacer(1, 4))

    # Experiment metadata
    meta_data = [
        ["Experiment ID", experiment_data.get("experiment_id", "")],
        ["Session ID", experiment_data.get("session_id", "")],
        ["Session Title", experiment_data.get("session_title", "")],
        ["Experiment Type", experiment_data.get("experiment_type", "")],
        ["Status", experiment_data.get("status", "")],
        ["Submitted At", experiment_data.get("submitted_at", "")],
    ]
    meta_table = Table(meta_data, colWidths=[1.5*inch, 3*inch])
    meta_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 0), (-1, -1), [colors.white, colors.Color(240 / 255, 240 / 255, 240 / 255)]),
    ]))
    elements.append(meta_table)
    elements.append(Spacer(1, 12))

    # Helper function to add a section
    def add_section(title: str, data: list):
        if not data:
            return
        elements.append(Paragraph(title, styles['Heading2']))
        table = Table(data, colWidths=[2*inch, 3*inch])
        table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 0), (-1, -1), [colors.white, colors.Color(240 / 255, 240 / 255, 240 / 255)]),
        ]))
        elements.append(table)
        elements.append(Spacer(1, 6))

    # Configuration section
    config = experiment_data.get("configuration")
    config_data = [["Parameter", "Value"]]
    if config:
        exp_type = experiment_data.get("experiment_type", "")
        if exp_type == "simple-pendulum":
            config_data += [
                ["Length (m)", f"{config.get('length_m', '')}"],
                ["Gravity (m/s2)", f"{config.get('gravity_m_s2', 9.81)}"],
                ["Release Angle (deg)", f"{config.get('release_angle_deg', 10)}"],
            ]
        elif exp_type in ["vernier-caliper", "micrometer"]:
            config_data += [
                ["Instrument", config.get("instrument", "")],
                ["Unit", config.get("unit", "")],
                ["Least Count (mm)", f"{config.get('least_count_mm', '')}"],
                ["Zero Error (mm)", f"{config.get('zero_error_mm', 0)}"],
            ]
        elif exp_type == "solution-calorimetry":
            config_data += [
                ["Solution Mass (g)", f"{config.get('solution_mass_g', '')}"],
                ["Specific Heat Capacity (J/gK)", f"{config.get('specific_heat_capacity_j_g_k', '')}"],
                ["Acid Concentration (mol/L)", f"{config.get('acid_concentration_mol_l', '')}"],
                ["Acid Volume (mL)", f"{config.get('acid_volume_ml', '')}"],
                ["Base Concentration (mol/L)", f"{config.get('base_concentration_mol_l', '')}"],
                ["Base Volume (mL)", f"{config.get('base_volume_ml', '')}"],
            ]
        elif exp_type == "bisection-method":
            config_data += [
                ["Expression", f"{config.get('expression', '')}"],
                ["Lower Bound", f"{config.get('lower_bound', '')}"],
                ["Upper Bound", f"{config.get('upper_bound', '')}"],
                ["Tolerance", f"{config.get('tolerance', '')}"],
                ["Max Iterations", f"{config.get('max_iterations', 50)}"],
            ]
    add_section("Configuration", config_data)

    # Prediction section
    prediction = experiment_data.get("prediction")
    if prediction:
        pred_data = [["Parameter", "Value"]]
        predicted_value = str(prediction.get("predicted_period_s", prediction.get("predicted_value_mm", "")))
        pred_data += [
            ["Submitted At", prediction.get("submitted_at", "")],
            ["Predicted Value", predicted_value],
            ["Explanation", prediction.get("explanation", "") or ""],
            ["Confidence", f"{prediction.get('confidence', '')}" if prediction.get("confidence") is not None else ""],
        ]
        add_section("Prediction", pred_data)

    # Theory section
    theory = experiment_data.get("theory")
    if theory:
        theor_data = [["Parameter", "Value"]]
        theor_data += [
            ["Theoretical Period (s)", f"{theory.get('theoretical_period_s', '')}"],
            ["Model Name", theory.get("model_name", "")],
            ["Model Version", theory.get("model_version", "")],
        ]
        assumptions = theory.get("assumptions", [])
        if assumptions:
            theor_data += [["Assumptions", "; ".join(assumptions)]]
        add_section("Theory", theor_data)

    # Simulation section
    simulation = experiment_data.get("simulation")
    if simulation:
        sim_data = [["Parameter", "Value"]]
        sim_data += [
            ["Simulated Period (s)", f"{simulation.get('simulated_period_s', '')}"],
            ["Observation Count", str(len(simulation.get("observations", [])))],
        ]
        add_section("Simulation", sim_data)

    # Trials section
    trials = experiment_data.get("trials", [])
    if trials:
        trial_data = [["Trial #", "Entered Length (mm)", "Length Unit", "Entered Time (s)", "Time Unit",
                       "Oscillations", "Calculated Period (s)", "Status", "Issue Note"]]
        for trial in trials:
            trials_list = [
                str(trial.get("trial_number", "")),
                str(trial.get("entered_length", "")),
                trial.get("length_unit", ""),
                str(trial.get("entered_time", "")),
                trial.get("time_unit", ""),
                str(trial.get("oscillations_count", "")),
                str(trial.get("calculated_period_s", "")),
                trial.get("status", ""),
                trial.get("issue_note", "") or "",
            ]
            trial_data.append(trials_list)
        add_section("Trial Evidence", trial_data)

    # Build PDF
    doc.build(elements)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes


def _pdf_table(rows: list, col_widths: list[float] | None = None) -> Table:
    """Build a consistently styled reportlab table."""
    table = Table(rows, colWidths=col_widths or [2 * inch, 4 * inch])
    table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.black),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                (
                    "ROWBACKGROUNDS",
                    (0, 0),
                    (-1, -1),
                    [colors.white, colors.Color(240 / 255, 240 / 255, 240 / 255)],
                ),
            ]
        )
    )
    return table


def export_classroom_csv(classroom_data: dict) -> bytes:
    """Export a classroom investigation summary as CSV bytes."""
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(["PRITHVI LAB Classroom Investigation Summary"])
    writer.writerow(["Classroom ID", classroom_data.get("classroom_id", "")])
    writer.writerow(["Name", classroom_data.get("name", "")])
    writer.writerow(["Grade Level", classroom_data.get("grade_level", "")])
    writer.writerow(["Academic Year", classroom_data.get("academic_year", "")])
    writer.writerow(
        ["Total Investigations", classroom_data.get("total_investigations", 0)]
    )
    writer.writerow(["Accepted Groups", classroom_data.get("accepted_groups", 0)])
    writer.writerow(["Returned Groups", classroom_data.get("returned_groups", 0)])
    writer.writerow(["Rejected Groups", classroom_data.get("rejected_groups", 0)])
    writer.writerow(["Pending Reviews", classroom_data.get("pending_reviews", 0)])
    writer.writerow(["", ""])

    investigations = classroom_data.get("investigations") or []
    writer.writerow(["Investigations"])
    writer.writerow(
        [
            "Session ID",
            "Title",
            "Status",
            "Access Mode",
            "Experiment",
            "Version",
            "Total Groups",
            "Started Groups",
            "Submitted Groups",
            "Accepted Groups",
            "Returned Groups",
            "Rejected Groups",
            "Pending Reviews",
            "Started At",
            "Closed At",
        ]
    )
    for item in investigations:
        writer.writerow(
            [
                item.get("session_id", ""),
                item.get("title", ""),
                item.get("status", ""),
                item.get("access_mode", ""),
                item.get("experiment_key", ""),
                item.get("experiment_version", ""),
                item.get("total_groups", 0),
                item.get("started_groups", 0),
                item.get("submitted_groups", 0),
                item.get("accepted_groups", 0),
                item.get("returned_groups", 0),
                item.get("rejected_groups", 0),
                item.get("pending_reviews", 0),
                item.get("started_at") or "",
                item.get("closed_at") or "",
            ]
        )

    return output.getvalue().encode("utf-8")


def export_teacher_overview_csv(overview_data: dict) -> bytes:
    """Export the teacher dashboard overview as CSV bytes."""
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(["PRITHVI LAB Teacher Overview"])
    writer.writerow(["Teacher", overview_data.get("teacher_name", "")])
    writer.writerow(
        ["Active Investigations", overview_data.get("active_investigations", 0)]
    )
    writer.writerow(["Total Classrooms", overview_data.get("total_classrooms", 0)])
    writer.writerow(["Total Groups", overview_data.get("total_groups", 0)])
    writer.writerow(["Pending Reviews", overview_data.get("pending_reviews", 0)])
    writer.writerow(
        ["Reviewed Submissions", overview_data.get("reviewed_submissions", 0)]
    )
    writer.writerow(
        ["Completed Investigations", overview_data.get("completed_investigations", 0)]
    )
    writer.writerow(["", ""])

    recent = overview_data.get("recent_investigations") or []
    writer.writerow(["Recent Investigations"])
    writer.writerow(["Session ID", "Title", "Status", "Classroom", "Created At"])
    for item in recent:
        writer.writerow(
            [
                item.get("session_id", ""),
                item.get("title", ""),
                item.get("status", ""),
                item.get("classroom_name") or "",
                item.get("created_at") or "",
            ]
        )
    writer.writerow(["", ""])

    pending = overview_data.get("pending_review_items") or []
    writer.writerow(["Pending Review Items"])
    writer.writerow(["Experiment ID", "Group", "Session", "Submitted At", "Status"])
    for item in pending:
        writer.writerow(
            [
                item.get("experiment_id", ""),
                item.get("group_name", ""),
                item.get("session_title", ""),
                item.get("submitted_at") or "",
                item.get("attempt_status", ""),
            ]
        )

    return output.getvalue().encode("utf-8")


def _report_pdf(title: str, summary_rows: list, sections: list[tuple[str, list]]) -> bytes:
    """Render a titled PDF with a summary table and optional sections."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        topMargin=0.5 * inch,
        bottomMargin=0.5 * inch,
        leftMargin=0.5 * inch,
        rightMargin=0.5 * inch,
    )
    styles = getSampleStyleSheet()
    elements = [
        Paragraph(
            title,
            ParagraphStyle(
                "ReportTitle", parent=styles["Title"], fontSize=16, spaceAfter=12
            ),
        ),
        Spacer(1, 4),
    ]

    if summary_rows:
        elements.append(_pdf_table(summary_rows, [1.5 * inch, 3 * inch]))
        elements.append(Spacer(1, 12))

    for heading, rows in sections:
        if not rows:
            continue
        elements.append(Paragraph(heading, styles["Heading2"]))
        elements.append(_pdf_table(rows))
        elements.append(Spacer(1, 6))

    doc.build(elements)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes


def export_classroom_pdf(classroom_data: dict) -> bytes:
    """Export a classroom investigation summary as PDF bytes."""
    summary = [
        ["Parameter", "Value"],
        ["Classroom ID", str(classroom_data.get("classroom_id", ""))],
        ["Name", str(classroom_data.get("name", ""))],
        ["Grade Level", str(classroom_data.get("grade_level", ""))],
        ["Academic Year", str(classroom_data.get("academic_year", ""))],
        ["Total Investigations", str(classroom_data.get("total_investigations", 0))],
        ["Accepted Groups", str(classroom_data.get("accepted_groups", 0))],
        ["Returned Groups", str(classroom_data.get("returned_groups", 0))],
        ["Rejected Groups", str(classroom_data.get("rejected_groups", 0))],
        ["Pending Reviews", str(classroom_data.get("pending_reviews", 0))],
    ]

    investigation_rows = [
        [
            "Title",
            "Status",
            "Total",
            "Submitted",
            "Accepted",
            "Returned",
            "Rejected",
            "Pending",
        ]
    ]
    for item in classroom_data.get("investigations") or []:
        investigation_rows.append(
            [
                str(item.get("title", "")),
                str(item.get("status", "")),
                str(item.get("total_groups", 0)),
                str(item.get("submitted_groups", 0)),
                str(item.get("accepted_groups", 0)),
                str(item.get("returned_groups", 0)),
                str(item.get("rejected_groups", 0)),
                str(item.get("pending_reviews", 0)),
            ]
        )

    return _report_pdf(
        "PRITHVI LAB Classroom Summary",
        summary,
        [("Investigations", investigation_rows if len(investigation_rows) > 1 else [])],
    )


def export_teacher_overview_pdf(overview_data: dict) -> bytes:
    """Export the teacher dashboard overview as PDF bytes."""
    summary = [
        ["Parameter", "Value"],
        ["Teacher", str(overview_data.get("teacher_name", ""))],
        ["Active Investigations", str(overview_data.get("active_investigations", 0))],
        ["Total Classrooms", str(overview_data.get("total_classrooms", 0))],
        ["Total Groups", str(overview_data.get("total_groups", 0))],
        ["Pending Reviews", str(overview_data.get("pending_reviews", 0))],
        ["Reviewed Submissions", str(overview_data.get("reviewed_submissions", 0))],
        ["Completed Investigations", str(overview_data.get("completed_investigations", 0))],
    ]

    pending_rows = [["Group", "Session", "Submitted At", "Status"]]
    for item in overview_data.get("pending_review_items") or []:
        pending_rows.append(
            [
                str(item.get("group_name", "")),
                str(item.get("session_title", "")),
                str(item.get("submitted_at") or ""),
                str(item.get("attempt_status", "")),
            ]
        )

    return _report_pdf(
        "PRITHVI LAB Teacher Overview",
        summary,
        [("Pending Review Items", pending_rows if len(pending_rows) > 1 else [])],
    )
