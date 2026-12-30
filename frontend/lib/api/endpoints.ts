/**
 * Backend endpoint paths (based on existing FastAPI contracts).
 * Keep paths centralized; do not hardcode endpoint strings in UI components.
 */
export const API_ENDPOINTS = {
  auth: {
    csrf: "/api/v1/auth/csrf",
    login: "/api/v1/auth/login",
    passwordResetRequest: "/api/v1/auth/password-reset-requests",
    refresh: "/api/v1/auth/refresh",
    logout: "/api/v1/auth/logout",
    me: "/api/v1/auth/me",
  },
  students: {
    me: "/api/v1/students/me",
    academic: "/api/v1/students/me/academic",
  },
  subjects: {
    list: "/api/v1/subjects",
  },
  attendance: {
    overall: "/api/v1/attendance",
    bySubject: (subjectCode: string) => `/api/v1/attendance/${encodeURIComponent(subjectCode)}`,
  },
  assignments: {
    list: "/api/v1/assignments",
    upcoming: "/api/v1/assignments/upcoming",
    missed: "/api/v1/assignments/missed",
    completed: "/api/v1/assignments/completed",
    byId: (id: number | string) => `/api/v1/assignments/${id}`,
  },
  syllabus: {
    list: "/api/v1/syllabus",
    bySubject: (subjectCode: string) => `/api/v1/syllabus/${encodeURIComponent(subjectCode)}`,
    search: "/api/v1/syllabus/search",
  },
  chat: {
    send: "/api/v1/chat",
    conversations: "/api/v1/chat/conversations",
    conversationById: (id: number | string) => `/api/v1/chat/conversations/${id}`,
  },
} as const;
