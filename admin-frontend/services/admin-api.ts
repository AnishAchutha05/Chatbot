import { adminApiFetch, ensureAdminCsrfToken } from "@/lib/api/client";
import { buildQuery } from "@/lib/api/query";
import type {
  AdminMe,
  AssignmentDetail,
  AssignmentListResponse,
  AttendanceListResponse,
  AttendanceRecordItem,
  AuditLogListResponse,
  DashboardResponse,
  MetaResponse,
  PasswordResetListResponse,
  PasswordResetRequestItem,
  StudentDetail,
  StudentListResponse,
  StudentSummary,
  SubjectEnrollmentsResponse,
  SubjectListResponse,
  SubjectSummary,
  SyllabusDocumentSummary,
  SyllabusIngestResponse,
  SyllabusListResponse,
} from "@/types/admin";

// ---------- Auth ----------

export async function getAdminMe(): Promise<AdminMe> {
  return adminApiFetch<AdminMe>("/internal/auth/me", { skipAuthEvent: true });
}

export async function adminLoginRequest(payload: {
  username: string;
  password: string;
}): Promise<void> {
  await ensureAdminCsrfToken();
  await adminApiFetch<{ message: string }>("/internal/auth/login", {
    method: "POST",
    body: payload,
    skipAuthEvent: true,
  });
}

export async function adminLogoutRequest(): Promise<void> {
  await adminApiFetch<{ message: string }>("/internal/auth/logout", {
    method: "POST",
    skipAuthEvent: true,
  });
}

// ---------- Meta / Dashboard ----------

export async function getMeta(): Promise<MetaResponse> {
  return adminApiFetch<MetaResponse>("/internal/meta");
}

export async function getDashboard(): Promise<DashboardResponse> {
  return adminApiFetch<DashboardResponse>("/internal/dashboard");
}

// ---------- Students ----------

export type StudentListParams = {
  search?: string;
  branch_id?: number | null;
  semester_id?: number | null;
  account_status?: string;
  page?: number;
  page_size?: number;
};

export async function listStudents(params: StudentListParams): Promise<StudentListResponse> {
  return adminApiFetch<StudentListResponse>(`/internal/students${buildQuery(params)}`);
}

export async function getStudent(id: number): Promise<StudentDetail> {
  return adminApiFetch<StudentDetail>(`/internal/students/${id}`);
}

export type StudentCreatePayload = {
  usn: string;
  name: string;
  serial_number?: string | null;
  branch_id: number;
  semester_id: number;
  password: string;
};

export async function createStudent(payload: StudentCreatePayload): Promise<StudentDetail> {
  return adminApiFetch<StudentDetail>("/internal/students", {
    method: "POST",
    body: payload,
  });
}

export type StudentUpdatePayload = {
  usn?: string;
  name?: string;
  serial_number?: string | null;
  branch_id?: number;
  semester_id?: number;
};

export async function updateStudent(
  id: number,
  payload: StudentUpdatePayload,
): Promise<StudentDetail> {
  return adminApiFetch<StudentDetail>(`/internal/students/${id}`, {
    method: "PATCH",
    body: payload,
  });
}

export async function updateStudentCredentials(
  id: number,
  payload: { account_status?: "active" | "disabled"; password?: string },
): Promise<StudentDetail> {
  return adminApiFetch<StudentDetail>(`/internal/students/${id}/credentials`, {
    method: "PUT",
    body: payload,
  });
}

export async function deleteStudent(id: number): Promise<void> {
  await adminApiFetch(`/internal/students/${id}`, { method: "DELETE" });
}

// ---------- Subjects ----------

export type SubjectListParams = {
  search?: string;
  semester_id?: number | null;
  page?: number;
  page_size?: number;
};

export async function listSubjects(params: SubjectListParams): Promise<SubjectListResponse> {
  return adminApiFetch<SubjectListResponse>(`/internal/subjects${buildQuery(params)}`);
}

export async function createSubject(payload: {
  subject_code: string;
  subject_name: string;
  semester_id: number;
}): Promise<SubjectSummary> {
  return adminApiFetch<SubjectSummary>("/internal/subjects", { method: "POST", body: payload });
}

export async function updateSubject(
  id: number,
  payload: { subject_code?: string; subject_name?: string; semester_id?: number },
): Promise<SubjectSummary> {
  return adminApiFetch<SubjectSummary>(`/internal/subjects/${id}`, {
    method: "PATCH",
    body: payload,
  });
}

export async function deleteSubject(id: number): Promise<void> {
  await adminApiFetch(`/internal/subjects/${id}`, { method: "DELETE" });
}

export async function getSubjectEnrollments(
  id: number,
  search?: string,
): Promise<SubjectEnrollmentsResponse> {
  return adminApiFetch<SubjectEnrollmentsResponse>(
    `/internal/subjects/${id}/enrollments${buildQuery({ search })}`,
  );
}

export async function enrollStudent(subjectId: number, studentId: number): Promise<void> {
  await adminApiFetch(`/internal/subjects/${subjectId}/students/${studentId}`, {
    method: "POST",
  });
}

export async function unenrollStudent(subjectId: number, studentId: number): Promise<void> {
  await adminApiFetch(`/internal/subjects/${subjectId}/students/${studentId}`, {
    method: "DELETE",
  });
}

// ---------- Attendance ----------

export type AttendanceListParams = {
  search?: string;
  subject_id?: number | null;
  student_id?: number | null;
  page?: number;
  page_size?: number;
};

export async function listAttendance(
  params: AttendanceListParams,
): Promise<AttendanceListResponse> {
  return adminApiFetch<AttendanceListResponse>(`/internal/attendance${buildQuery(params)}`);
}

export async function upsertAttendance(
  studentSubjectId: number,
  payload: { attended_classes: number; total_classes: number },
): Promise<AttendanceRecordItem> {
  return adminApiFetch<AttendanceRecordItem>(
    `/internal/attendance/${studentSubjectId}`,
    { method: "PUT", body: payload },
  );
}

// ---------- Assignments ----------

export type AssignmentListParams = {
  search?: string;
  subject_id?: number | null;
  page?: number;
  page_size?: number;
};

export async function listAssignments(
  params: AssignmentListParams,
): Promise<AssignmentListResponse> {
  return adminApiFetch<AssignmentListResponse>(`/internal/assignments${buildQuery(params)}`);
}

export async function getAssignment(id: number): Promise<AssignmentDetail> {
  return adminApiFetch<AssignmentDetail>(`/internal/assignments/${id}`);
}

export type AssignmentCreatePayload = {
  subject_id: number;
  title: string;
  description?: string | null;
  deadline: string;
};

export async function createAssignment(
  payload: AssignmentCreatePayload,
): Promise<AssignmentDetail> {
  return adminApiFetch<AssignmentDetail>("/internal/assignments", {
    method: "POST",
    body: payload,
  });
}

export async function updateAssignment(
  id: number,
  payload: {
    subject_id?: number;
    title?: string;
    description?: string | null;
    deadline?: string;
  },
): Promise<AssignmentDetail> {
  return adminApiFetch<AssignmentDetail>(`/internal/assignments/${id}`, {
    method: "PATCH",
    body: payload,
  });
}

export async function deleteAssignment(id: number): Promise<void> {
  await adminApiFetch(`/internal/assignments/${id}`, { method: "DELETE" });
}

// ---------- Syllabus ----------

export type SyllabusListParams = {
  search?: string;
  subject_id?: number | null;
  academic_year_id?: number | null;
  active?: boolean | null;
  page?: number;
  page_size?: number;
};

export async function listSyllabus(
  params: SyllabusListParams,
): Promise<SyllabusListResponse> {
  return adminApiFetch<SyllabusListResponse>(`/internal/syllabus${buildQuery(params)}`);
}

export async function ingestSyllabus(payload: {
  subject_code: string;
  academic_year_start: number;
  academic_year_end: number;
  version: string;
  set_active: boolean;
  file: File;
}): Promise<SyllabusIngestResponse> {
  const form = new FormData();
  form.set("subject_code", payload.subject_code);
  form.set("academic_year_start", String(payload.academic_year_start));
  form.set("academic_year_end", String(payload.academic_year_end));
  form.set("version", payload.version);
  form.set("set_active", payload.set_active ? "true" : "false");
  form.set("file", payload.file, payload.file.name);
  return adminApiFetch<SyllabusIngestResponse>("/internal/syllabus/ingest", {
    method: "POST",
    formData: form,
  });
}

export async function activateSyllabus(
  documentId: number,
): Promise<SyllabusDocumentSummary> {
  return adminApiFetch<SyllabusDocumentSummary>(
    `/internal/syllabus/${documentId}/activate`,
    { method: "PATCH" },
  );
}

export async function deactivateSyllabus(
  documentId: number,
): Promise<SyllabusDocumentSummary> {
  return adminApiFetch<SyllabusDocumentSummary>(
    `/internal/syllabus/${documentId}/deactivate`,
    { method: "PATCH" },
  );
}

export async function deleteSyllabus(documentId: number): Promise<void> {
  await adminApiFetch(`/internal/syllabus/${documentId}`, { method: "DELETE" });
}

// ---------- Password reset requests ----------

export async function listPasswordResets(params: {
  status?: string;
  search?: string;
  page?: number;
  page_size?: number;
}): Promise<PasswordResetListResponse> {
  return adminApiFetch<PasswordResetListResponse>(
    `/internal/password-reset-requests${buildQuery(params)}`,
  );
}

export async function getPasswordReset(id: number): Promise<PasswordResetRequestItem> {
  return adminApiFetch<PasswordResetRequestItem>(`/internal/password-reset-requests/${id}`);
}

export async function approvePasswordReset(
  id: number,
  newPassword?: string,
): Promise<PasswordResetRequestItem> {
  return adminApiFetch<PasswordResetRequestItem>(
    `/internal/password-reset-requests/${id}/approve`,
    {
      method: "POST",
      body: newPassword === undefined ? undefined : { new_password: newPassword },
    },
  );
}

export async function rejectPasswordReset(id: number): Promise<PasswordResetRequestItem> {
  return adminApiFetch<PasswordResetRequestItem>(
    `/internal/password-reset-requests/${id}/reject`,
    { method: "POST" },
  );
}

// ---------- Audit logs ----------

export async function listAuditLogs(params: {
  admin_id?: number | null;
  action?: string;
  entity_type?: string;
  entity_id?: number | null;
  page?: number;
  page_size?: number;
}): Promise<AuditLogListResponse> {
  return adminApiFetch<AuditLogListResponse>(`/internal/audit-logs${buildQuery(params)}`);
}

export type { StudentSummary, SubjectSummary };
