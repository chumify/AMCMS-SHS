-- AMCMS PostgreSQL/Supabase schema
-- Run once in Supabase SQL Editor.
-- Application tables are protected by FastAPI RBAC; enable RLS below.

create extension if not exists pgcrypto;

create type user_role as enum (
  'student', 'teacher', 'adviser', 'registrar', 'guidance', 'principal', 'admin'
);

create table users (
  id uuid primary key default gen_random_uuid(),
  email varchar(255) not null unique,
  account_id varchar(50) not null unique,
  auth_user_id varchar(36) unique,
  password_hash varchar(255) not null,
  email_verified boolean not null default false,
  must_change_password boolean not null default false,
  role user_role not null,
  first_name varchar(100) not null,
  last_name varchar(100) not null,
  honorific varchar(20),
  is_active boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index ix_users_email on users (email);
create index ix_users_account_id on users (account_id);
create index ix_users_auth_user_id on users (auth_user_id);

create table students (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null unique references users(id) on delete cascade,
  student_id_number varchar(50) not null unique,
  grade_level varchar(20) not null,
  section varchar(50) not null,
  strand varchar(50),
  created_at timestamptz not null default now()
);
create index ix_students_student_id_number on students (student_id_number);

create table teachers (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null unique references users(id) on delete cascade,
  department varchar(100),
  created_at timestamptz not null default now()
);

create table auth_action_tokens (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references users(id) on delete cascade,
  token_hash varchar(64) not null unique,
  purpose varchar(32) not null,
  expires_at timestamptz not null,
  attempt_count integer not null default 0,
  used_at timestamptz,
  created_at timestamptz not null default now()
);
create index ix_auth_action_tokens_user_id on auth_action_tokens (user_id);

create table class_sections (
  id uuid primary key default gen_random_uuid(),
  name varchar(100) not null unique,
  grade_level varchar(20) not null,
  strand varchar(50),
  section varchar(50) not null
);

create table subjects (
  id uuid primary key default gen_random_uuid(),
  code varchar(40) not null unique,
  name varchar(150) not null unique
);

create table student_enrollments (
  id uuid primary key default gen_random_uuid(),
  student_id uuid not null references users(id) on delete cascade,
  class_section_id uuid not null references class_sections(id) on delete cascade,
  subject_id uuid not null references subjects(id) on delete cascade,
  academic_year varchar(20) not null,
  grading_period varchar(40) not null,
  is_active boolean not null default true,
  constraint uq_student_subject_period unique (
    student_id, subject_id, academic_year, grading_period
  )
);
create index ix_student_enrollments_student_id on student_enrollments (student_id);

create table teacher_assignments (
  id uuid primary key default gen_random_uuid(),
  teacher_id uuid not null references users(id) on delete cascade,
  class_section_id uuid not null references class_sections(id) on delete cascade,
  subject_id uuid not null references subjects(id) on delete cascade,
  academic_year varchar(20) not null,
  grading_period varchar(40) not null,
  constraint uq_teacher_class_subject_period unique (
    teacher_id, class_section_id, subject_id, academic_year, grading_period
  )
);

create table adviser_assignments (
  id uuid primary key default gen_random_uuid(),
  adviser_id uuid not null references users(id) on delete cascade,
  class_section_id uuid not null references class_sections(id) on delete cascade,
  constraint uq_adviser_class_section unique (adviser_id, class_section_id)
);

create table attendance_sessions (
  id uuid primary key default gen_random_uuid(),
  teacher_id uuid not null references users(id) on delete cascade,
  class_section_id uuid references class_sections(id) on delete restrict,
  subject_id uuid references subjects(id) on delete restrict,
  class_name varchar(100) not null,
  subject_name varchar(150) not null,
  academic_year varchar(20) not null default '2026-2027',
  grading_period varchar(40) not null default 'Unspecified',
  scheduled_start_at timestamptz,
  scheduled_end_at timestamptz,
  status varchar(20) not null default 'active',
  created_at timestamptz not null default now(),
  ended_at timestamptz
);
create index ix_attendance_sessions_teacher_id on attendance_sessions (teacher_id);

create table student_qr_tokens (
  id uuid primary key default gen_random_uuid(),
  student_id uuid not null references users(id) on delete cascade,
  token_hash varchar(64) not null unique,
  expires_at timestamptz not null,
  used_at timestamptz,
  created_at timestamptz not null default now()
);
create index ix_student_qr_tokens_student_id on student_qr_tokens (student_id);
create index ix_student_qr_tokens_token_hash on student_qr_tokens (token_hash);

create table attendance_records (
  id uuid primary key default gen_random_uuid(),
  session_id uuid not null references attendance_sessions(id) on delete cascade,
  student_id uuid not null references users(id) on delete cascade,
  status varchar(20) not null default 'present',
  excuse_classification varchar(30) not null default 'unclassified',
  recording_method varchar(20) not null default 'teacher_scan',
  timestamp timestamptz not null default now(),
  constraint uq_attendance_session_student unique (session_id, student_id)
);
create index ix_attendance_records_student_id on attendance_records (student_id);

create table attendance_corrections (
  id uuid primary key default gen_random_uuid(),
  record_id uuid not null references attendance_records(id) on delete cascade,
  original_status varchar(20) not null,
  corrected_status varchar(20) not null,
  reason varchar(1000) not null,
  approved_by uuid not null references users(id) on delete restrict,
  corrected_at timestamptz not null default now()
);
create index ix_attendance_corrections_record_id on attendance_corrections (record_id);

create table student_cases (
  id uuid primary key default gen_random_uuid(),
  student_id uuid not null references users(id) on delete cascade,
  subject_id uuid not null references subjects(id) on delete restrict,
  class_section_id uuid not null references class_sections(id) on delete restrict,
  teacher_id uuid not null references users(id) on delete restrict,
  adviser_id uuid references users(id) on delete set null,
  guidance_id uuid references users(id) on delete set null,
  trigger_record_id uuid not null references attendance_records(id) on delete restrict,
  academic_year varchar(20) not null,
  absence_count integer not null default 2,
  status varchar(40) not null default 'pending_adviser',
  adviser_remarks text,
  guidance_remarks text,
  intervention_level integer,
  guidance_endorsed_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint uq_case_student_subject_year unique (student_id, subject_id, academic_year)
);
create index ix_student_cases_student_id on student_cases (student_id);
create index ix_student_cases_subject_id on student_cases (subject_id);

create table intervention_levels (
  id uuid primary key default gen_random_uuid(),
  level integer not null unique,
  name varchar(100) not null,
  description text not null,
  criteria text not null default '',
  responsible_personnel text not null default '',
  required_activities text not null default '',
  required_documents text not null default '',
  follow_up_schedule text not null default '',
  completion_requirements text not null default '',
  escalation_conditions text not null default '',
  is_configured boolean not null default false
);

create table intervention_records (
  id uuid primary key default gen_random_uuid(),
  case_id uuid not null references student_cases(id) on delete cascade,
  level integer not null,
  activity text not null,
  outcome text,
  conducted_by uuid not null references users(id) on delete restrict,
  created_at timestamptz not null default now()
);
create index ix_intervention_records_case_id on intervention_records (case_id);

create table document_requests (
  id uuid primary key default gen_random_uuid(),
  case_id uuid not null references student_cases(id) on delete cascade,
  student_id uuid not null references users(id) on delete cascade,
  category varchar(100) not null,
  due_date date,
  requires_guidance_review boolean not null default true,
  requested_by uuid not null references users(id) on delete restrict,
  is_required boolean not null default true,
  created_at timestamptz not null default now()
);
create index ix_document_requests_case_id on document_requests (case_id);
create index ix_document_requests_student_id on document_requests (student_id);

create table document_submissions (
  id uuid primary key default gen_random_uuid(),
  request_id uuid not null references document_requests(id) on delete cascade,
  case_id uuid not null references student_cases(id) on delete cascade,
  student_id uuid not null references users(id) on delete cascade,
  original_filename varchar(255) not null,
  storage_path varchar(512) not null,
  version integer not null,
  status varchar(40) not null default 'submitted',
  uploaded_at timestamptz not null default now(),
  constraint uq_document_submission_version unique (request_id, version)
);
create index ix_document_submissions_request_id on document_submissions (request_id);
create index ix_document_submissions_case_id on document_submissions (case_id);

create table document_reviews (
  id uuid primary key default gen_random_uuid(),
  submission_id uuid not null references document_submissions(id) on delete cascade,
  stage varchar(20) not null,
  decision varchar(40) not null,
  reviewer_id uuid not null references users(id) on delete restrict,
  remarks text,
  reviewed_at timestamptz not null default now()
);

create table admission_slips (
  id uuid primary key default gen_random_uuid(),
  case_id uuid not null references student_cases(id) on delete restrict,
  student_id uuid not null references users(id) on delete restrict,
  reference_number varchar(50) unique,
  status varchar(40) not null default 'not_yet_eligible',
  pdf_path varchar(512),
  issued_by uuid references users(id) on delete set null,
  issued_at timestamptz,
  created_at timestamptz not null default now(),
  constraint uq_admission_slip_case unique (case_id)
);
create index ix_admission_slips_case_id on admission_slips (case_id);

create table principal_escalations (
  id uuid primary key default gen_random_uuid(),
  case_id uuid not null references student_cases(id) on delete cascade,
  trigger_record_id uuid not null references attendance_records(id) on delete restrict,
  subject_id uuid not null references subjects(id) on delete restrict,
  absence_count integer not null,
  status varchar(30) not null default 'pending',
  decision text,
  decided_by uuid references users(id) on delete set null,
  created_at timestamptz not null default now(),
  decided_at timestamptz,
  constraint uq_principal_escalation_case unique (case_id)
);
create index ix_principal_escalations_case_id on principal_escalations (case_id);

create table principal_decisions (
  id uuid primary key default gen_random_uuid(),
  escalation_id uuid not null references principal_escalations(id) on delete cascade,
  principal_id uuid not null references users(id) on delete restrict,
  decision varchar(100) not null,
  remarks text not null,
  created_at timestamptz not null default now()
);
create index ix_principal_decisions_escalation_id on principal_decisions (escalation_id);

create table user_notifications (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references users(id) on delete cascade,
  event_type varchar(60) not null,
  message text not null,
  entity_type varchar(40),
  entity_id varchar(36),
  read_at timestamptz,
  created_at timestamptz not null default now()
);
create index ix_user_notifications_user_id on user_notifications (user_id);

create table audit_logs (
  id uuid primary key default gen_random_uuid(),
  actor_id uuid not null references users(id) on delete restrict,
  action varchar(100) not null,
  entity_type varchar(40) not null,
  entity_id varchar(36) not null,
  details text not null default '',
  created_at timestamptz not null default now()
);
create index ix_audit_logs_actor_id on audit_logs (actor_id);

create table appointments (
  id uuid primary key default gen_random_uuid(),
  case_id uuid not null references student_cases(id) on delete cascade,
  student_id uuid not null references users(id) on delete cascade,
  staff_id uuid not null references users(id) on delete restrict,
  scheduled_at timestamptz not null,
  purpose text not null,
  status varchar(30) not null default 'scheduled',
  created_at timestamptz not null default now()
);

-- Keep direct browser access disabled. FastAPI uses the service role and
-- continues to enforce application RBAC for every operation.
alter table users enable row level security;
alter table students enable row level security;
alter table teachers enable row level security;
alter table auth_action_tokens enable row level security;
alter table class_sections enable row level security;
alter table subjects enable row level security;
alter table student_enrollments enable row level security;
alter table teacher_assignments enable row level security;
alter table adviser_assignments enable row level security;
alter table attendance_sessions enable row level security;
alter table student_qr_tokens enable row level security;
alter table attendance_records enable row level security;
alter table attendance_corrections enable row level security;
alter table student_cases enable row level security;
alter table intervention_levels enable row level security;
alter table intervention_records enable row level security;
alter table document_requests enable row level security;
alter table document_submissions enable row level security;
alter table document_reviews enable row level security;
alter table admission_slips enable row level security;
alter table principal_escalations enable row level security;
alter table principal_decisions enable row level security;
alter table user_notifications enable row level security;
alter table audit_logs enable row level security;
alter table appointments enable row level security;
