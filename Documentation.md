# Adaptive Quiz App Documentation

## 1. Project Overview

### 1.1 Project Title
Adaptive Quiz App

### 1.2 Objective
The goal of this project is to build a web-based quiz platform that adapts question difficulty in real time based on student performance. The system is designed to improve engagement, personalize assessment, and give teachers better insight into learning progress.

### 1.3 Core Outcomes Delivered
- secure authentication for students and teachers
- database-driven quiz creation and participation
- adaptive question difficulty based on performance
- automatic grading and scoring
- student analytics dashboard
- teacher management dashboard
- notification support for publishing and grading events
- responsive web UI
- automated backend testing

## 2. Technology Stack

### 2.1 Backend
- Django `4.2.7`
- Django REST Framework `3.14.0`
- SimpleJWT `5.5.0`
- django-cors-headers `4.3.1`
- SQLite for development
- python-decouple
- python-dotenv

### 2.2 Frontend
- React `18.2.0`
- TypeScript
- Axios
- React Router DOM
- Chart.js
- react-chartjs-2
- react-scripts

### 2.3 Testing
- Django test framework
- pytest
- pytest-django
- coverage

## 3. System Architecture

The project follows a two-tier web architecture:

1. React frontend handles UI, routing, dashboards, quiz play, and analytics charts.
2. Django REST backend handles authentication, business logic, adaptive difficulty, persistence, and API responses.

### 3.1 High-Level Flow

1. User logs in through the frontend.
2. Frontend stores JWT access and refresh tokens.
3. Frontend calls secured backend API endpoints.
4. Backend validates the token and user role.
5. Backend serves quizzes, questions, scores, notifications, and analytics.
6. During quiz play, the backend evaluates recent student performance and chooses the next question difficulty.

## 4. Project Structure

```text
adaptive-quiz-app/
├── backend/
│   ├── app/
│   │   ├── analytics.py
│   │   ├── difficulty_adapter.py
│   │   ├── models.py
│   │   ├── serializers.py
│   │   ├── signals.py
│   │   ├── views.py
│   │   └── tests/
│   ├── config/
│   │   ├── settings.py
│   │   └── urls.py
│   ├── manage.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── context/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── App.tsx
│   │   └── App.css
│   └── package.json
├── docs/
├── README.md
├── PROJECT_SUMMARY.md
└── Documentation.md
```

## 5. Functional Modules

### 5.1 Authentication Module
Supports:
- user registration
- JWT-based login
- role-based access control
- token refresh

Roles:
- `student`
- `teacher`

### 5.2 Quiz Management Module
Teacher capabilities:
- create quizzes
- add questions
- add multiple-choice options
- set difficulty level for each question
- publish quizzes
- delete quizzes

### 5.3 Quiz Participation Module
Student capabilities:
- view published quizzes
- start adaptive quiz session
- answer MCQ questions
- receive only 20 questions per attempt from a larger bank
- complete quiz and get a score

### 5.4 Grading Module
System automatically:
- checks selected option correctness
- awards points
- calculates total score
- calculates max score attempted
- computes final accuracy percentage

### 5.5 Analytics Module
Student analytics include:
- total quizzes completed
- average accuracy
- total points
- overall accuracy
- difficulty tracking
- score history charts

Teacher analytics include:
- total quizzes
- published quizzes
- total questions
- total attempts
- average student accuracy
- recent student scores

### 5.6 Notification Module
Notifications are generated for:
- quiz publication
- score calculation
- student completion events

## 6. Database Design

The project uses eight main models.

### 6.1 CustomUser
Purpose:
- extends Django user model
- adds role-based behavior

Main fields:
- username
- email
- password
- first_name
- last_name
- role

### 6.2 Quiz
Purpose:
- stores quiz metadata

Main fields:
- title
- description
- created_by
- created_at
- updated_at
- is_published

### 6.3 Question
Purpose:
- stores question text and difficulty

Main fields:
- quiz
- text
- difficulty_level
- points
- order

Difficulty values:
- `1` easy
- `2` medium
- `3` hard

### 6.4 Option
Purpose:
- stores MCQ answer choices

Main fields:
- question
- text
- is_correct
- order

### 6.5 StudentQuizSession
Purpose:
- tracks one student’s active or completed attempt for a quiz

Main fields:
- student
- quiz
- status
- current_difficulty_level
- started_at
- updated_at
- completed_at

### 6.6 Response
Purpose:
- stores each answered question

Main fields:
- session
- question
- selected_option
- is_correct
- time_spent_seconds
- points_earned
- answered_at

### 6.7 Score
Purpose:
- stores final quiz result summary

Main fields:
- student
- quiz
- total_points
- max_points
- accuracy
- completed_at

### 6.8 DifficultyTracking
Purpose:
- stores adaptive performance metrics

Main fields:
- student
- quiz
- current_difficulty_level
- success_rate_recent
- avg_time_spent
- total_responses
- correct_responses
- updated_at

### 6.9 Notification
Purpose:
- stores in-app notifications

Main fields:
- recipient
- notification_type
- title
- message
- quiz
- is_read
- created_at

## 7. Adaptive AI Logic

### 7.1 Overview
This project currently uses a rule-based adaptive algorithm, not a trained ML model. It still qualifies as an AI-style adaptive system because the application dynamically reacts to learner performance and changes quiz difficulty accordingly.

### 7.1.1 Project Objective Coverage
The project objective "Apply AI algorithms to adjust question difficulty based on performance" is implemented in this system through an adaptive decision engine in:

- `backend/app/difficulty_adapter.py`

This engine analyzes student quiz behavior in real time and selects the difficulty of the next question automatically.

### 7.2 Current Behavior
The backend does not simply look at raw accuracy. It computes a composite performance signal using:
- recent correctness
- average response time
- recent correct streaks
- recent incorrect streaks
- difficulty of recently answered questions

### 7.3 Recent Response Window
The algorithm evaluates the most recent `5` responses for a student within a quiz.

### 7.4 Difficulty Adjustment Logic
The adaptive engine:

1. starts a student at difficulty `1`
2. updates tracking after every response
3. calculates a composite adaptation score
4. chooses the next difficulty:

- promote when performance is strong
- demote when performance is weak
- maintain when performance is mixed

### 7.4.1 AI Algorithm Used
The implemented AI-style algorithm is an adaptive rule-based performance model.

It uses these inputs:
- recent answer correctness
- recent response speed
- correct answer streaks
- incorrect answer streaks
- difficulty level of recently answered questions

It produces this output:
- next question difficulty level

This means the system behaves like an intelligent adaptive tutor:
- if a student consistently answers correctly and quickly, harder questions are selected
- if a student answers incorrectly or too slowly, easier questions are selected
- if performance is average, the system stays near the current level

### 7.5 Adaptive Score Components
- correctness improves the score
- fast answers add a positive adjustment
- slow answers reduce the score
- a correct streak adds bonus weight
- repeated misses add penalty weight
- doing well on harder questions adds extra confidence

### 7.5.1 Simplified Decision Formula
The system calculates a composite performance score from recent responses and then applies decision thresholds:

```text
performance_score =
    accuracy_score
    + speed_adjustment
    + streak_adjustment
    + difficulty_adjustment
```

Then:

```text
if performance_score >= promotion_threshold:
    next_level = current_level + 1
elif performance_score <= demotion_threshold:
    next_level = current_level - 1
else:
    next_level = current_level
```

The final difficulty is always kept within:
- Easy = 1
- Medium = 2
- Hard = 3

### 7.6 Question Selection Rule
From a 60-question bank:
- 20 easy
- 20 medium
- 20 hard

Each student attempt receives only `20` questions total.

The system:
- chooses the next target difficulty
- selects an unanswered question from that level when available
- falls back to another valid unanswered question if needed
- stops after `20` answered questions

### 7.6.1 Example Adaptive Scenario

Example:

1. Student starts at Easy
2. Student answers several Easy questions correctly and quickly
3. System raises difficulty to Medium
4. Student continues performing well
5. System raises difficulty to Hard
6. Student begins making mistakes and taking longer
7. System drops difficulty back to Medium

This allows the quiz to match the learner's actual performance level during the attempt.

### 7.7 Benefits
- avoids overly easy repetition
- avoids overwhelming struggling students
- personalizes the quiz experience
- preserves a larger teacher-created question bank

## 8. API Documentation

Base API prefix:
`/api/`

### 8.1 Authentication Endpoints

`POST /api/auth/register/`
- register new user

`POST /api/auth/login/`
- obtain JWT access and refresh tokens

`POST /api/auth/refresh/`
- refresh access token

### 8.2 User Endpoints

`GET /api/users/me/`
- get current authenticated user

### 8.3 Quiz Endpoints

`GET /api/quizzes/`
- list quizzes

`POST /api/quizzes/`
- create quiz as teacher

`GET /api/quizzes/{id}/`
- retrieve quiz details

`PATCH /api/quizzes/{id}/`
- update quiz

`DELETE /api/quizzes/{id}/`
- delete quiz

`GET /api/quizzes/{id}/questions/`
- list quiz questions

`POST /api/quizzes/{id}/start/`
- start student session

`POST /api/quizzes/{id}/next_question/`
- fetch next adaptive question

`POST /api/quizzes/{id}/submit_response/`
- submit student answer

`POST /api/quizzes/{id}/complete/`
- complete quiz and calculate score

### 8.4 Question Endpoints

`GET /api/questions/`
- list questions

`POST /api/questions/`
- create question with options

### 8.5 Session Endpoints

`GET /api/sessions/`
- list student sessions

`GET /api/sessions/{id}/`
- view session detail

### 8.6 Score Endpoints

`GET /api/scores/`
- list scores

`GET /api/scores/summary/`
- student summary metrics

`GET /api/scores/teacher_dashboard/`
- teacher dashboard summary

### 8.7 Difficulty Tracking Endpoints

`GET /api/difficulty-tracking/`
- list adaptive tracking records

### 8.8 Notification Endpoints

`GET /api/notifications/`
- list notifications

`GET /api/notifications/unread_count/`
- get unread count

`POST /api/notifications/{id}/mark_as_read/`
- mark one notification as read

`POST /api/notifications/mark_all_read/`
- mark all notifications as read

## 9. Frontend Pages

### 9.1 Login Page
Features:
- username/password login
- role-based redirect after login

### 9.2 Register Page
Features:
- account creation
- role selection

### 9.3 Student Dashboard
Features:
- available quizzes
- summary cards
- notifications
- analytics navigation

### 9.4 Teacher Dashboard
Features:
- quiz creation
- question creation
- quiz publishing
- recent score view
- notifications

### 9.5 Quiz Player
Features:
- adaptive question delivery
- MCQ option rendering
- timer per question
- 20-question session limit
- score display on completion

### 9.6 Analytics Page
Features:
- line chart for progress trend
- bar chart for score comparison
- doughnut chart for difficulty placement
- detailed results list

## 10. Security Design

Implemented security features:
- JWT-based authentication
- role-based endpoint restrictions
- password hashing through Django authentication system
- CORS configuration for frontend/backend communication
- ORM-based protection against SQL injection
- restricted notification creation

## 11. Validation and Business Rules

### 11.1 Question Validation
- each question must have at least 2 answer options
- at least 1 option must be correct

### 11.2 Session Rules
- one student has one active session per quiz
- duplicate answer submission for the same question is blocked
- each attempt stops after 20 responses

### 11.3 Visibility Rules
- students see only published quizzes
- teachers see their own quizzes and analytics

## 12. Testing

### 12.1 Current Verification Status
Verified successfully:
- backend test suite passed with `49` tests
- frontend production build completed successfully

### 12.2 Backend Test Coverage Includes
- authentication endpoints
- quiz CRUD behavior
- question creation
- quiz participation flow
- adaptive difficulty behavior
- multi-student quiz attempts
- notification behavior
- 20-question session limit

### 12.3 Commands Used

Backend tests:

```bash
cd backend
venv\Scripts\python.exe manage.py test app.tests
```

Frontend build:

```bash
cd frontend
npm run build
```

## 13. Setup Instructions

### 13.1 Backend Setup

```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Backend runs at:
- `http://localhost:8000`

### 13.2 Frontend Setup

```bash
cd frontend
npm install
npm start
```

Frontend runs at:
- `http://localhost:3000`

## 14. Current Data Strategy

The live quiz bank currently supports a balanced adaptive structure:
- 20 easy questions
- 20 medium questions
- 20 hard questions

This allows the system to:
- serve only 20 questions per attempt
- vary the difficulty dynamically
- avoid showing the entire bank every time

## 15. Limitations

Current limitations:
- SQLite is used for development, not ideal for large-scale production
- adaptive logic is rule-based, not ML-trained
- no teacher UI yet for tuning adaptation thresholds
- no question editing page yet for existing questions
- no background scheduler for timed quiz release

## 16. Suggested Future Improvements

### 16.1 AI Enhancements
- machine learning difficulty prediction
- student ability profiling
- knowledge-gap modeling
- question recommendation by topic weakness

### 16.2 Product Enhancements
- teacher controls for adaptive aggressiveness
- question editing interface
- bulk import of question banks
- scheduling for quiz release
- result export
- leaderboard or gamification features

### 16.3 Technical Enhancements
- PostgreSQL migration
- Redis caching
- Docker deployment
- CI/CD pipeline
- API rate limiting
- audit logging

## 17. Conclusion

Adaptive Quiz App is a complete full-stack project that meets the main objectives of the assignment:
- database design for users, quizzes, questions, and scores
- secure login for students and teachers
- quiz creation, participation, and grading
- AI-style adaptive difficulty adjustment
- dashboards and analytics
- notifications
- responsive UI
- workflow and AI logic documentation

The system is now functional, tested, and ready for demonstration or further enhancement.
