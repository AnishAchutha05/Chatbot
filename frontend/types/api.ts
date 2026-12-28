/** Shared TypeScript contracts mirroring existing backend Pydantic schemas. */

export type AuthMe = {
  student_id: number;
  usn: string;
  name: string;
};

export type StudentProfile = {
  id: number;
  usn: string;
  name: string;
  serial_number: string | null;
  branch_id: number;
  semester_id: number;
};

export type StudentAcademic = {
  student_id: number;
  usn: string;
  name: string;
  branch_id: number;
  branch_name: string;
  branch_code: string;
  semester_id: number;
  semester_number: number;
  academic_year_id: number;
  academic_year_start: number;
  academic_year_end: number;
};

export type Subject = {
  id: number;
  subject_code: string;
  subject_name: string;
  semester_id: number;
  semester_number: number;
};

export type AttendanceItem = {
  subject_id: number;
  subject_code: string;
  subject_name: string;
  attended_classes: number;
  total_classes: number;
  attendance_percentage: number;
  updated_at: string | null;
};

export type OverallAttendance = {
  student_id: number;
  total_attended_classes: number;
  total_classes: number;
  overall_attendance_percentage: number;
  subjects: AttendanceItem[];
};

export type AssignmentStatus = "upcoming" | "missed" | "completed";

export type Assignment = {
  id: number;
  subject_id: number;
  subject_code: string;
  subject_name: string;
  title: string;
  description: string | null;
  deadline: string;
  announced_at: string;
  submitted_at: string | null;
  status: AssignmentStatus | string;
};

export type SyllabusDocument = {
  id: number;
  subject_id: number;
  subject_code: string;
  subject_name: string;
  academic_year_id: number;
  academic_year_start: number;
  academic_year_end: number;
  version: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
};

export type SyllabusSearchResult = {
  chunk_id: number;
  subject_code: string;
  subject_name: string;
  syllabus_document_id: number;
  version: string;
  content: string;
  metadata: Record<string, unknown>;
  score: number | null;
};

export type SyllabusSearchResponse = {
  query: string;
  subject_code: string | null;
  academic_year_start: number;
  academic_year_end: number;
  top_k: number;
  results: SyllabusSearchResult[];
};

export type ConversationSummary = {
  id: number;
  title: string | null;
  created_at: string;
};

export type ChatMessageRecord = {
  id: number;
  role: string;
  content: string;
  created_at: string;
};

export type ConversationDetail = {
  id: number;
  title: string | null;
  created_at: string;
  messages: ChatMessageRecord[];
};
