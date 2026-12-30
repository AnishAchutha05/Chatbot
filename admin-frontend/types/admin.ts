export type PageMeta = {
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
};

export type AdminMe = {
  id: number;
  username: string;
};

export type BranchRef = {
  id: number;
  code: string;
  name: string;
};

export type AcademicYearRef = {
  id: number;
  start_year: number;
  end_year: number;
};

export type SemesterRef = {
  id: number;
  semester_number: number;
  academic_year_id: number;
  academic_year_start: number;
  academic_year_end: number;
};

export type SubjectRef = {
  id: number;
  subject_code: string;
  subject_name: string;
  semester_id: number;
  semester_number: number;
};

export type MetaResponse = {
  branches: BranchRef[];
  academic_years: AcademicYearRef[];
  semesters: SemesterRef[];
  subjects: SubjectRef[];
};

export type StudentSummary = {
  id: number;
  usn: string;
  name: string;
  serial_number: string | null;
  branch_id: number;
  branch_code: string;
  branch_name: string;
  semester_id: number;
  semester_number: number;
  academic_year_id: number;
  academic_year_start: number;
  academic_year_end: number;
  account_status: "active" | "disabled";
  enrolled_subjects: number;
};

export type StudentEnrollmentDetail = {
  student_subject_id: number;
  subject_id: number;
  subject_code: string;
  subject_name: string;
  attended_classes: number;
  total_classes: number;
  attendance_percentage: number;
  updated_at: string | null;
};

export type StudentDetail = StudentSummary & {
  enrollments: StudentEnrollmentDetail[];
};

export type StudentListResponse = {
  items: StudentSummary[];
  meta: PageMeta;
};

export type SubjectSummary = {
  id: number;
  subject_code: string;
  subject_name: string;
  semester_id: number;
  semester_number: number;
  academic_year_id: number;
  academic_year_start: number;
  academic_year_end: number;
  enrolled_students: number;
  assignment_count: number;
  syllabus_document_count: number;
};

export type SubjectListResponse = {
  items: SubjectSummary[];
  meta: PageMeta;
};

export type EnrollmentStudent = {
  id: number;
  usn: string;
  name: string;
  branch_code: string;
  semester_number: number;
};

export type EnrolledStudent = EnrollmentStudent & {
  student_subject_id: number;
  attended_classes: number;
  total_classes: number;
  attendance_percentage: number;
};

export type SubjectEnrollmentsResponse = {
  subject_id: number;
  subject_code: string;
  subject_name: string;
  enrolled: EnrolledStudent[];
  available: EnrollmentStudent[];
};

export type AttendanceRecordItem = {
  student_subject_id: number;
  attendance_id: number | null;
  student_id: number;
  usn: string;
  student_name: string;
  branch_code: string;
  subject_id: number;
  subject_code: string;
  subject_name: string;
  attended_classes: number;
  total_classes: number;
  attendance_percentage: number;
  updated_at: string | null;
};

export type AttendanceListResponse = {
  items: AttendanceRecordItem[];
  meta: PageMeta;
};

export type AssignmentSummary = {
  id: number;
  subject_id: number;
  subject_code: string;
  subject_name: string;
  title: string;
  description: string | null;
  deadline: string;
  announced_at: string;
  total_students: number;
  completed_count: number;
  upcoming_count: number;
  missed_count: number;
};

export type AssignmentListResponse = {
  items: AssignmentSummary[];
  meta: PageMeta;
};

export type AssignmentStudentStatus = {
  student_id: number;
  usn: string;
  name: string;
  status: string;
  submitted_at: string | null;
};

export type AssignmentDetail = AssignmentSummary & {
  students: AssignmentStudentStatus[];
};

export type SyllabusDocumentSummary = {
  id: number;
  subject_id: number;
  subject_code: string;
  subject_name: string;
  academic_year_id: number;
  academic_year_start: number;
  academic_year_end: number;
  version: string;
  is_active: boolean;
  chunk_count: number;
  created_at: string;
  updated_at: string;
};

export type SyllabusListResponse = {
  items: SyllabusDocumentSummary[];
  meta: PageMeta;
};

export type SyllabusIngestResponse = {
  message: string;
  syllabus_document_id: number;
  subject_code: string;
  academic_year_start: number;
  academic_year_end: number;
  version: string;
  is_active: boolean;
  chunk_count: number;
};

export type PasswordResetRequestItem = {
  id: number;
  student_id: number;
  usn: string;
  student_name: string;
  status: "pending" | "completed" | "rejected";
  requested_at: string;
  resolved_at: string | null;
  resolved_by: number | null;
  resolved_by_username: string | null;
  has_proposed_password: boolean;
};

export type PasswordResetListResponse = {
  items: PasswordResetRequestItem[];
  meta: PageMeta;
};

export type AuditLogItem = {
  id: number;
  admin_id: number | null;
  admin_username: string | null;
  action: string;
  entity_type: string;
  entity_id: number | null;
  timestamp: string;
};

export type AuditLogListResponse = {
  items: AuditLogItem[];
  meta: PageMeta;
};

export type DashboardBranchStat = {
  branch_id: number;
  branch_code: string;
  branch_name: string;
  student_count: number;
};

export type DashboardAssignmentItem = {
  id: number;
  subject_code: string;
  subject_name: string;
  title: string;
  deadline: string;
  total_students: number;
};

export type DashboardResetItem = {
  id: number;
  student_id: number;
  usn: string;
  student_name: string;
  requested_at: string;
};

export type DashboardActivityItem = {
  id: number;
  admin_username: string | null;
  action: string;
  entity_type: string;
  entity_id: number | null;
  timestamp: string;
};

export type DashboardResponse = {
  total_students: number;
  total_subjects: number;
  total_enrollments: number;
  total_assignments: number;
  branch_distribution: DashboardBranchStat[];
  attendance_overview: {
    total_attended_classes: number;
    total_classes: number;
    attendance_percentage: number;
    attendance_records: number;
  };
  upcoming_assignments: DashboardAssignmentItem[];
  pending_reset_count: number;
  pending_reset_requests: DashboardResetItem[];
  recent_activity: DashboardActivityItem[];
};
