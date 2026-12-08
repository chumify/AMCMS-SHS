export interface WorkflowCase {
	id: string;
	student_id: string;
	student_name: string;
	student_number: string;
	year_level: string | null;
	section: string | null;
	subject_name: string;
	class_name: string;
	academic_year: string;
	absence_count: number;
	trigger_record_id: string;
	status: string;
	adviser_remarks: string | null;
	guidance_remarks: string | null;
	intervention_level: number | null;
	guidance_endorsed_at: string | null;
	interventions: WorkflowIntervention[];
	created_at: string;
}

export interface WorkflowIntervention {
	id: string;
	level: number;
	activity: string;
	outcome: string | null;
	conducted_by: string;
	created_at: string | null;
}

export interface DocumentSubmission {
	id: string;
	request_id: string;
	case_id: string;
	student_id: string;
	category: string;
	original_filename: string;
	version: number;
	status: string;
	uploaded_at: string;
	due_date: string | null;
	reviews: Array<{
		stage: string;
		decision: string;
		reviewer_id: string;
		remarks: string;
		reviewed_at: string;
	}>;
}

export interface DocumentRequest {
	id: string;
	case_id: string;
	student_id: string;
	category: string;
	due_date: string | null;
	requires_guidance_review: boolean;
	is_required: boolean;
	submission: DocumentSubmission | null;
}

export interface InterventionLevelConfiguration {
	level: number;
	name: string;
	description: string;
	criteria: string;
	responsible_personnel: string;
	required_activities: string;
	required_documents: string;
	follow_up_schedule: string;
	completion_requirements: string;
	escalation_conditions: string;
	is_configured: boolean;
}

export interface PrincipalEscalation {
	id: string;
	case_id: string;
	student_id: string;
	student_name: string;
	subject: string;
	absence_count: number;
	triggered_at: string;
	previous_intervention_level: number | null;
	case_status: string;
	status: string;
	decisions: Array<{
		decision: string;
		remarks: string;
		principal_id: string;
		created_at: string;
	}>;
}

export interface WorkflowNotification {
	id: string;
	event_type: string;
	message: string;
	entity_type: string | null;
	entity_id: string | null;
	read_at: string | null;
	created_at: string;
}

export interface AuditLogEntry {
	id: string;
	actor_id: string;
	actor_name: string;
	actor_role: string;
	action: string;
	entity_type: string;
	entity_id: string;
	details: string | null;
	created_at: string;
}
