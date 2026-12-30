import { API_ENDPOINTS } from "@/lib/api/endpoints";
import { authRequest } from "@/services/api/http";
import type {
  Assignment,
  AttendanceItem,
  OverallAttendance,
  Subject,
  SyllabusDocument,
  SyllabusSearchResponse,
} from "@/types/api";

export async function getOverallAttendance(): Promise<OverallAttendance> {
  return authRequest<OverallAttendance>(API_ENDPOINTS.attendance.overall, { method: "GET" });
}

export async function getSubjectAttendance(subjectCode: string): Promise<AttendanceItem> {
  return authRequest<AttendanceItem>(API_ENDPOINTS.attendance.bySubject(subjectCode), {
    method: "GET",
  });
}

export async function getAssignments(): Promise<Assignment[]> {
  return authRequest<Assignment[]>(API_ENDPOINTS.assignments.list, { method: "GET" });
}

export async function getUpcomingAssignments(): Promise<Assignment[]> {
  return authRequest<Assignment[]>(API_ENDPOINTS.assignments.upcoming, { method: "GET" });
}

export async function getMissedAssignments(): Promise<Assignment[]> {
  return authRequest<Assignment[]>(API_ENDPOINTS.assignments.missed, { method: "GET" });
}

export async function getCompletedAssignments(): Promise<Assignment[]> {
  return authRequest<Assignment[]>(API_ENDPOINTS.assignments.completed, { method: "GET" });
}

export async function getSubjects(): Promise<Subject[]> {
  return authRequest<Subject[]>(API_ENDPOINTS.subjects.list, { method: "GET" });
}

export async function getSyllabusDocuments(): Promise<SyllabusDocument[]> {
  return authRequest<SyllabusDocument[]>(API_ENDPOINTS.syllabus.list, { method: "GET" });
}

export async function searchSyllabus(payload: {
  query: string;
  subject_code?: string | null;
  top_k?: number | null;
}): Promise<SyllabusSearchResponse> {
  return authRequest<SyllabusSearchResponse>(API_ENDPOINTS.syllabus.search, {
    method: "POST",
    csrf: true,
    body: payload,
  });
}
