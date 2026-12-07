import api from './api';

export interface AttendanceSummary {
	total_sessions: number;
	total_records: number;
	present: number;
	late: number;
	absent: number;
	excused: number;
	attendance_rate: number;
	on_time_rate: number;
}

export interface SectionAttendanceRow {
	class_name: string;
	enrolled: number;
	sessions: number;
	present: number;
	late: number;
	absent: number;
	excused: number;
	attendance_rate: number;
}

export interface SubjectAttendanceRow {
	subject_name: string;
	sessions: number;
	present: number;
	late: number;
	absent: number;
	excused: number;
	attendance_rate: number;
}

export interface MonthlyAttendanceRow {
	month: string;
	present: number;
	late: number;
	absent: number;
	excused: number;
	attendance_rate: number;
}

export interface AttendanceReportResponse {
	report_type: string;
	summary: AttendanceSummary;
	by_section: SectionAttendanceRow[];
	by_subject: SubjectAttendanceRow[];
	monthly_trends: MonthlyAttendanceRow[];
	sections: string[];
	months: string[];
}

export interface InterventionReportResponse {
	report_type: string;
	summary: {
		total_cases: number;
		pending_adviser: number;
		under_guidance: number;
		endorsed: number;
		slip_issued: number;
		escalated: number;
		total_interventions: number;
		resolved_rate: number;
	};
	by_level: { level: number; count: number }[];
}

export function buildReportQuery(params: { class_name?: string; month?: string }): string {
	const search = new URLSearchParams();
	if (params.class_name) search.set('class_name', params.class_name);
	if (params.month) search.set('month', params.month);
	const qs = search.toString();
	return qs ? `?${qs}` : '';
}

export async function getAttendanceReport(params: { class_name?: string; month?: string } = {}) {
	return api.get<AttendanceReportResponse>(`/reports/attendance${buildReportQuery(params)}`);
}

export async function getInterventionReport() {
	return api.get<InterventionReportResponse>('/reports/interventions');
}

export async function downloadReportFile(endpoint: string, filename: string): Promise<string | null> {
	const result = await api.download(endpoint);
	if (!result.data) {
		return result.error ?? 'Unable to download report.';
	}
	const url = URL.createObjectURL(result.data);
	const anchor = document.createElement('a');
	anchor.href = url;
	anchor.download = filename;
	anchor.click();
	URL.revokeObjectURL(url);
	return null;
}

