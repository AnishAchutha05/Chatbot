
# Frontend & UI/UX Design — Student Academic Assistant

## 1. Overview

The frontend consists of two separate interfaces:

1. Student Portal — the primary student-facing application.
2. Admin Portal — a private interface for managing academic information.

The AI chatbot is the central feature of the Student Portal and the primary interaction point for students.

Both portals will follow a consistent visual identity while serving different purposes.

---

## 2. Visual Identity and Design System

The application will follow a minimalistic, warm and premium visual design inspired by coffee-cream aesthetics.

### Colour Palette

| Usage | Colour |
|---|---|
| Main Background | Warm Coffee Cream |
| Primary Text | #403E3D |
| Accent Colour | #FFD700 |
| Card and Surface Background | #FFFFFF |
| Supporting Borders | #000000 |

The accent colour will be used selectively for active navigation, highlights, indicators and important interface elements.

Black and white will be used for borders and visual separation where appropriate.

### Typography

| Usage | Font |
|---|---|
| Page Titles | Davinci |
| Section Headings | Davinci |
| Subheadings | Davinci |
| Important Highlighted Words | Davinci |
| Body Text | Google Sans Flex |
| Navigation | Google Sans Flex |
| Buttons and Form Fields | Google Sans Flex |
| Tables and Data | Google Sans Flex |

Both fonts will be included locally in the frontend.

The typography should maintain readability and visual consistency throughout the application.

---

## 3. Student Portal

The Student Portal is the primary interface through which students interact with their academic information.

The AI chatbot will be the main feature and default landing page after login.

### 3.1 AI Assistant

The chatbot will occupy the central workspace and receive the strongest visual emphasis.

Features:

- Main conversational interface.
- Conversation history.
- Start new conversations.
- Suggested academic questions.
- Streaming AI responses.
- Markdown-formatted responses.
- Persistent student memory.
- Context-aware academic responses.
- Loading and error states.

The chatbot will support questions about:

- Student information.
- Academic details.
- Attendance.
- Assignments.
- Syllabus.
- General academic queries.

### 3.2 Dashboard

The dashboard provides a quick overview of the student's academic information.

Features:

- Personalised welcome message.
- Student information summary.
- Overall attendance.
- Upcoming assignments.
- Recently announced assignments.
- Quick access to the AI Assistant.

### 3.3 Attendance

Features:

- Overall attendance percentage.
- Subject-wise attendance.
- Attended classes versus total classes.
- Visual attendance indicators.

### 3.4 Assignments

Features:

- Upcoming assignments.
- Completed assignments.
- Missed assignments.
- Assignment descriptions.
- Deadlines.
- Subject information.

### 3.5 Syllabus

Features:

- Subject-wise syllabus.
- Module and unit organisation.
- Topic browsing.
- Access to syllabus documents.
- Ability to ask the AI Assistant questions about the syllabus.

### 3.6 My Profile

Features:

- Student name.
- USN.
- Serial number.
- Branch.
- Semester and academic details.
- Account settings.
- Logout.

---

## 4. Student Portal Layout

The proposed layout consists of:

### Left Sidebar

- AI Assistant.
- Dashboard.
- Attendance.
- Assignments.
- Syllabus.
- My Profile.
- Conversation history.

### Top Navigation Bar

- Current page title.
- Student identity.
- Account menu.

### Main Content Area

Displays the currently selected page.

The AI Assistant will have a large central conversational workspace rather than being implemented as a small floating chatbot.

The interface should prioritise the chatbot while keeping other academic sections easily accessible.

---

## 5. Admin Portal

The Admin Portal is a private interface used to manage academic information.

It is separate from the public Student Portal and will not expose administrative functionality through public routes.

### 5.1 Admin Dashboard

Features:

- Total student records.
- Subject overview.
- Recent academic updates.
- Pending password-reset requests.

### 5.2 Student Management

Features:

- Add student records.
- Update student details.
- Search students by USN.
- Manage student academic mappings.

### 5.3 Subject Management

Features:

- Add and update subjects.
- Manage subject codes.
- Associate subjects with semesters.

### 5.4 Attendance Management

Features:

- Search students by USN.
- Select subjects.
- Update attended classes.
- Update total classes.
- Save attendance changes.

### 5.5 Assignment Management

Features:

- Create assignments.
- Select the relevant subject.
- Add descriptions and deadlines.
- Update assignment information.
- View student completion status.

### 5.6 Syllabus Management

Features:

- Upload syllabus PDFs.
- Associate documents with subjects.
- Manage academic years.
- Manage syllabus versions.
- Trigger document ingestion and embedding generation.
- Activate updated syllabus versions.

### 5.7 Password Requests

Features:

- View pending password-reset requests.
- Verify student identity.
- Reset student passwords.
- Mark requests as completed or rejected.

### 5.8 Audit Logs

Features:

- View administrative actions.
- Identify affected records.
- Review timestamps.
- Review administrator information.

---

## 6. Admin Portal Layout

The proposed layout consists of:

### Left Sidebar

- Admin Dashboard.
- Students.
- Subjects.
- Attendance.
- Assignments.
- Syllabus Management.
- Password Requests.
- Audit Logs.

### Top Navigation Bar

- Current section.
- Administrator information.
- Account menu.

### Main Content Area

Displays the selected administrative section, including forms, tables and management interfaces.

The Admin Portal will follow the same coffee-cream design language as the Student Portal.

---

## 7. Frontend Performance and Lazy Loading

Lazy loading will be implemented to avoid loading unnecessary components and information during the initial page load.

### Loading Strategy

| Component | Strategy |
|---|---|
| Initial page layout | Load immediately |
| AI chat interface | Load immediately |
| Dashboard data | Fetch when dashboard opens |
| Other portal pages | Route-based loading |
| Charts | Lazy load |
| Syllabus documents | Load on request |
| Conversation history | Load when needed |
| Long tables | Pagination |
| Heavy components | Dynamic imports |

### Additional Optimisations

- Next.js route-based code splitting.
- React lazy loading where appropriate.
- Skeleton loading states.
- Image optimisation.
- API request loading and error states.
- Avoid unnecessary repeated API calls.

---

## 8. Frontend Technology Stack

| Component | Technology |
|---|---|
| Framework | Next.js |
| UI Library | React |
| Programming Language | TypeScript |
| Styling | Tailwind CSS |
| UI Components | shadcn/ui |
| Icons | Lucide React |
| API Communication | Fetch API |
| Authentication | HttpOnly JWT Cookies |
| Chat Streaming | Server-Sent Events |
| Charts | Recharts |
| Heading Font | Davinci |
| Body Font | Google Sans Flex |

---

## 9. Frontend and Backend Integration

The frontend will communicate with the FastAPI backend through authenticated REST APIs.

### Authentication Flow

1. Student enters USN and password.
2. Frontend sends the login request to FastAPI.
3. Backend validates credentials.
4. Backend identifies the authenticated student.
5. Backend issues JWT authentication cookies.
6. Frontend accesses protected endpoints using the authenticated session.
7. Backend derives the student ID from the verified JWT.
8. Backend retrieves the corresponding student's information.
9. Frontend displays the returned data.

### Student Data Isolation

- Frontend will never determine student identity using a manually supplied student ID.
- Backend derives student identity from the authenticated session.
- Every protected endpoint enforces student ownership.
- Students cannot access another student's academic information.

### Communication

- HTTPS for API communication.
- JSON for request and response data.
- Server-Sent Events for streamed chatbot responses.
- HttpOnly and Secure cookies for authentication.

The frontend will never directly access PostgreSQL or Redis.

---

## 10. Frontend Project Organisation

Proposed directory structure:

```text
frontend/
│
├── student-portal/
│   ├── login/
│   ├── chat/
│   ├── dashboard/
│   ├── attendance/
│   ├── assignments/
│   ├── syllabus/
│   └── profile/
│
├── admin-portal/
│   ├── dashboard/
│   ├── students/
│   ├── subjects/
│   ├── attendance/
│   ├── assignments/
│   ├── syllabus/
│   ├── password-requests/
│   └── audit-logs/
│
└── shared/
    ├── components/
    ├── layouts/
    ├── styles/
    ├── fonts/
    └── utilities/
```

This is the proposed organisation. The final repository structure can be adjusted during implementation.

---

## 11. Final Frontend Design Decisions

1. The application will have separate Student and Admin Portals.
2. Both portals will follow a minimalistic coffee-cream visual identity.
3. Davinci will be used for titles, headings and important highlighted words.
4. Google Sans Flex will be used for general interface text.
5. #403E3D will be the primary text colour.
6. #FFD700, #FFFFFF and #000000 will be used as supporting colours.
7. The AI chatbot will be the central feature of the Student Portal.
8. The chatbot will be the default landing page after student login.
9. The Student Portal will include Dashboard, Attendance, Assignments, Syllabus and My Profile.
10. The Admin Portal will provide academic data management functionality.
11. The Admin Portal will remain private and separate from the public Student Portal.
12. Lazy loading and route-based code splitting will be implemented.
13. Pagination will be used for long lists and tables.
14. The frontend will communicate with FastAPI through authenticated APIs.
15. Student identity and data isolation will be enforced by the backend.
16. Server-Sent Events will support chatbot response streaming.
17. The frontend will not directly access PostgreSQL or Redis.

---

## 12. Overall Frontend Architecture

```mermaid
flowchart TB
    A["Student"] --> B["Student Portal"]
    C["Administrator"] --> D["Private Admin Portal"]

    subgraph FRONTEND["Frontend Layer"]
        B
        D
    end

    B --> E["Student REST APIs"]
    D --> F["Private Admin APIs"]

    subgraph BACKEND["Backend Layer"]
        E
        F
        G["Authentication and Authorisation"]
        H["Student Services"]
        I["Academic Management Services"]
        J["AI Chat and Agent Services"]
    end

    E --> G
    G --> H
    G --> J
    F --> G
    F --> I

    H --> K[("PostgreSQL")]
    I --> K
    J --> L["Gemini API"]
    J --> K
    J --> M[("Redis")]
```
