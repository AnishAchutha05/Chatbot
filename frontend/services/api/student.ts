import { API_ENDPOINTS } from "@/lib/api/endpoints";
import { authRequest } from "@/services/api/http";
import type { StudentAcademic, StudentProfile } from "@/types/api";

export async function getStudentProfile(): Promise<StudentProfile> {
  return authRequest<StudentProfile>(API_ENDPOINTS.students.me, { method: "GET" });
}

export async function getStudentAcademic(): Promise<StudentAcademic> {
  return authRequest<StudentAcademic>(API_ENDPOINTS.students.academic, { method: "GET" });
}
