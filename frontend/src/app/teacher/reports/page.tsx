"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { getTeacherOverview, getExperimentReport, classroomSummary, exportReportCSV, exportReportPDF } from "@/lib/api";
import { EmptyState, ErrorState, LoadingState, StatusBadge } from "@/components/common/States";

export default function TeacherReports() {
  const [overview, setOverview] = useState<any>(null);
  const [experimentReport, setExperimentReport] = useState<any>(null);
  const [classroomSummary, setClassroomSummary] = useState<any>(null);
  const [error, setError] = useState<string>("");
  const [exporting, setExporting] = useState<string | null>(null);

  const loadOverview = () => {
    setError("");
    getTeacherOverview().then(setOverview).catch((err: Error) =>
      setError(err instanceof Error ? err.message : "Could not load dashboard."),
    );
  };

  const loadExperimentReport = (experimentId: string) => {
    setError("");
    getExperimentReport(experimentId).then(setExperimentReport).catch((err: Error) =>
      setError(err instanceof Error ? err.message : "Could not load experiment report."),
    );
  };

  const loadClassroomSummary = (classroomId: string) => {
    setError("");
    classroomSummary(classroomId).then(setClassroomSummary).catch((err: Error) =>
      setError(err instanceof Error ? err.message : "Could not load classroom summary."),
    );
  };

  const handleExport = async (format: string) => {
    if (!experimentReport) return;
    setExporting(format);
    setError("");
    const params: Record<string, string> = {};
    if (format === "csv" || format === "pdf") {
      if (experimentReport?.experiment_id) {
        params.experiment_id = experimentReport.experiment_id;
      }
    }
    try {
      const response = format === "pdf"
        ? await exportReportPDF("student_experiment", params)
        : await exportReportCSV("student_experiment", params);
      const data: any = response;
      if (data?.csv_base64) {
        const byteChars = atob(data.csv_base64);
        const byteNumbers = new Uint8Array(byteChars.length);
        for (let i = 0; i < byteChars.length; i++) {
          byteNumbers[i] = byteChars.charCodeAt(i);
        }
        const blob = new Blob([byteNumbers], { type: "text/csv" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = data.filename || `${format}-report.csv`;
        a.click();
        URL.revokeObjectURL(url);
      } else if (data?.pdf_base64) {
        const byteChars = atob(data.pdf_base64);
        const byteNumbers = new Uint8Array(byteChars.length);
        for (let i = 0; i < byteChars.length; i++) {
          byteNumbers[i] = byteChars.charCodeAt(i);
        }
        const blob = new Blob([byteNumbers], { type: "application/pdf" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = data.filename || `${format}-report.pdf`;
        a.click();
        URL.revokeObjectURL(url);
      } else {
        setError("Export received unexpected response format");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Export failed");
    } finally {
      setExporting(null);
    }
  };

  if (error) {
    return <div className="t-content"><ErrorState title="Reports unavailable" message={error} onRetry={loadOverview} /></div>;
  }

  if (!overview && !experimentReport && !classroomSummary) {
    return <div className="t-content"><LoadingState label="Loading reports..." /></div>;
  }

  return (
    <div className="t-content">
      {overview && (
        <div>
          <h2>Teacher Overview</h2>
          <p>Active investigations: {overview?.active_investigations}</p>
          <p>Classrooms: {overview?.total_classrooms}</p>
          <p>Groups: {overview?.total_groups}</p>
        </div>
      )}

      {overview?.recent_investigations?.length > 0 && (
        <div>
          <h2>Recent investigations</h2>
          <Link href="/teacher/investigations">View all</Link>
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            {overview.recent_investigations.map((item: any) => (
              <Link key={item.session_id} href={`/teacher/investigations/${item.session_id}`} className="t-card" style={{ textDecoration: "none", color: "inherit" }}>
                <div>
                  <div>{item.title}</div>
                  <div>{item.classroom_name || "No classroom"} · {item.group_count} group{item.group_count === 1 ? "" : "s"}</div>
                </div>
                <div>{item.submitted_count}/{item.group_count} submitted · {item.completion_percent}%</div>
              </Link>
            ))}
          </div>
        </div>
      )}

      {overview?.pending_review_items?.length > 0 && (
        <div>
          <h2>Pending review</h2>
          <Link href="/teacher/reviews">Review queue</Link>
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            {overview.pending_review_items.map((item: any) => (
              <Link key={item.experiment_id} href={`/teacher/reviews/${item.experiment_id}`} className="t-card" style={{ textDecoration: "none", color: "inherit" }}>
                <div>
                  <div>{item.group_name}</div>
                  <div>{item.session_title}{item.classroom_name ? " · " + item.classroom_name : ""}</div>
                </div>
                <div>Submitted {item.submitted_at ? new Date(item.submitted_at).toLocaleString() : "—"} · revision {item.revision_number}</div>
              </Link>
            ))}
          </div>
        </div>
      )}

      {experimentReport && experimentReport.experiment_id && (
        <div>
          <h2>Experiment Details</h2>
          <div>
            <strong>ID:</strong> {experimentReport.experiment_id}
            <br /><strong>Type:</strong> {experimentReport.experiment_type}
            <br /><strong>Status:</strong> {experimentReport.status}
          </div>
          <div>
            <strong>Explanation:</strong> {experimentReport.explanation || "—"}
            <br /><strong>Revision:</strong> {experimentReport.revision_number || "—"}
          </div>
          {experimentReport.prediction && (
            <div>
              <strong>Prediction:</strong> {experimentReport.prediction?.predicted_period_s || experimentReport.prediction?.predicted_value_mm ? (experimentReport.prediction?.predicted_period_s ? `Period: ${experimentReport.prediction?.predicted_period_s}s` : `Value: ${experimentReport.prediction?.predicted_value_mm}mm`) : "—"}
            </div>
          )}
          {experimentReport.theory && (
            <div>
              <strong>Theory:</strong> {experimentReport.theory?.theoretical_period_s ? `Period: ${experimentReport.theory?.theoretical_period_s}s` : "—"}
              <br /><strong>Model:</strong> {experimentReport.theory?.model_name} v{experimentReport.theory?.model_version}
            </div>
          )}
          <div style={{ marginTop: 8 }}>
            <button className="t-btn" onClick={() => handleExport("csv")} disabled={exporting === "csv"}>
              Download CSV
            </button>
            <button className="t-btn t-btn--ghost" onClick={() => handleExport("pdf")} disabled={exporting === "pdf"}>
              Download PDF
            </button>
          </div>
        </div>
      )}

      {!overview && !experimentReport && !classroomSummary && (
        <EmptyState title="No reports yet" sub="Investigate experiments and review submissions to generate reports." action={<Link className="t-btn" href="/teacher/investigations">Start investigating</Link>} />
      )}
    </div>
  );
}