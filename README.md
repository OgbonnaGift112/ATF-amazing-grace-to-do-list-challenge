# Team Amazing Grace – Multi-User To-Do List Web Application

**ATF AI Challenge | Stage 4 – Warm Up Exercise**

## 1. Project Overview

The Team Amazing Grace To-Do List Web Application is a simple, responsive, multi-user task management platform developed as part of the ATF AI Challenge Warm Up Exercise.

The application enables users to create personal accounts, organise their activities into multiple task lists, manage individual tasks, and monitor their progress through a central dashboard.

The application is designed to provide a straightforward and user-friendly experience while demonstrating essential software development principles, including user authentication, database integration, data privacy, and CRUD (Create, Read, Update and Delete) operations.

## 2. Key Features

### User Authentication
- User registration with email and password.
- Secure login and logout functionality through Supabase Authentication.
- Input validation and user-friendly authentication error messages.
- Session management and token refresh handling.

### Task List Management
- Create new task lists with customised names.
- Rename existing lists.
- Delete lists with a confirmation step.
- View personal task lists from the dashboard.
- Access only lists associated with the authenticated account.

### Task Management
- Add tasks to individual lists.
- Edit task descriptions and notes.
- Mark tasks as completed or reopen completed tasks.
- Delete tasks with confirmation.
- Visually distinguish completed tasks from pending tasks.
- Display the number of outstanding tasks in each list.

### Data Management
- Store task lists and tasks in a cloud-hosted Supabase database.
- Associate records with authenticated user accounts.
- Apply user-level ownership checks during database operations.
- Support access to cloud-stored data across different devices.

## 3. Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Web application framework | Streamlit |
| Database platform | Supabase |
| Database engine | PostgreSQL |
| Authentication | Supabase Authentication |
| Configuration management | Python Dotenv |
| Version control | Git and GitHub |
| Deployment | Streamlit Community Cloud (proposed; confirm actual hosting before submission) |

## 4. Project Structure

The project is organised into modular files to improve maintainability and make development easier.

```text
ATF-amazing-grace-to-do-list-challenge/
│
├── .streamlit/
│   └── Streamlit configuration
│
├── tests/
│   └── Application test files
│
├── app.py
│   └── Main application entry point
│
├── auth.py
│   └── User registration, login,
│       session management and logout
│
├── database.py
│   └── Database operations and
│       task/list ownership checks
│
├── ui.py
│   └── User interface and dashboard
│
├── requirements.txt
│   └── Python dependencies
│
├── .gitignore
│   └── Files excluded from version control
│
└── README.md
    └── Project documentation
```

## 5. Database and Security

The application uses Supabase as its cloud database and authentication service.

The database stores user task lists and their associated tasks. Database operations are performed using the authenticated user's access token.

Security considerations include:

- Password authentication is handled by Supabase Authentication rather than storing passwords in application tables.
- User identity is used to associate task lists and items with their owners.
- Database operations include ownership checks.
- Supabase Row Level Security (RLS) should be enabled and correctly configured to enforce access restrictions at database level.
- API credentials and other sensitive configuration values must be stored securely and excluded from the public repository.
- The deployed application must use HTTPS.

**Security verification:** The team must confirm that the required RLS policies are active on both application tables before submission.

## 6. Installation and Local Setup

### Prerequisites

To run the application locally, you need:

- Python 3.9 or later (a compatible Python version).
- Git.
- A computer with internet access.
- Access to the project's Supabase configuration.

### Step 1: Clone the repository

```bash
git clone https://github.com/OgbonnaGift112/ATF-amazing-grace-to-do-list-challenge.git

cd ATF-amazing-grace-to-do-list-challenge
```

### Step 2: Create a virtual environment

```bash
python3 -m venv .venv
```

Activate it:

**macOS/Linux:**
```bash
source .venv/bin/activate
```

**Windows:**
```bash
.venv\Scripts\activate
```

### Step 3: Install dependencies

```bash
python -m pip install --upgrade pip

pip install -r requirements.txt
```

### Step 4: Configure environment variables

Create a `.env` file in the project root directory.

Add the following configuration:

```env
SUPABASE_URL=https://rvwhmbmxpqryoehxbehp.supabase.co
SUPABASE_KEY=sb_publishable_5VNHOVc_E-ckgokxCkdzJw_O16OLsJ-
```

Replace the placeholder values with the correct credentials provided by the project administrator.

Never commit the `.env` file or expose database credentials in the public repository.

### Step 5: Run the application

```bash
streamlit run app.py
```

Open the local application in your browser:

```text
http://localhost:8501
```

## 7. Running the Application

After launching the application:

1. Create a new account using an email address and password.
2. Log in with your registered credentials.
3. Create a new task list.
4. Add tasks to the list.
5. Edit, complete or reopen tasks.
6. Delete tasks or lists when necessary.
7. Log out when finished.

Each user should only be able to access their own task lists and associated items.

## 8. Testing and Quality Assurance

The application should be tested against the functional requirements of the ATF Warm Up Exercise Brief.

The Quality Assurance process should cover:

- User registration and authentication.
- Session behaviour.
- Task list creation, editing and deletion.
- Task creation, editing, completion and deletion.
- Open-task counting.
- Cross-device data access.
- User data isolation.
- Responsive behaviour on desktop and mobile devices.
- Deployment availability and HTTPS access.

Automated tests and manual functional tests should be completed before final submission. Any defects identified should be documented and communicated to the development team for resolution.

## 9. Deployment

The application is intended for deployment on a publicly accessible HTTPS hosting platform.

**Hosting platform:** To be confirmed.

**Live application URL:** [To be added after successful deployment.](https://atf-amazing-grace-to-do-list.streamlit.app/)

The deployed application must remain accessible throughout the judging period.

## 10. Project Deliverables

The team will provide the following deliverables:

1. Public live application URL.
2. Source code repository.
3. Project documentation (README).
4. Functional test account containing sample task lists with both completed and outstanding tasks.

A short demonstration video may also be provided as an additional deliverable.

## 11. Known Issues

Any outstanding defects, limitations or deployment issues identified during quality assurance testing will be documented here and updated before final submission.

## 12. Team

**Team Name:** Amazing Grace

**Challenge:** ATF AI Challenge – Warm Up Exercise

**Project:** Multi-User To-Do List Web Application

---

*Developed by Team Amazing Grace for the ATF AI Challenge.*
