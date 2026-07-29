# Adaptive Quiz App

Adaptive Quiz App is a full-stack web platform for teachers and students. It supports secure JWT authentication, quiz authoring, adaptive question delivery, grading, notifications, and progress dashboards.

## What is completed

- Django REST backend with models for users, quizzes, questions, options, sessions, responses, scores, notifications, and difficulty tracking
- React + TypeScript frontend for login, registration, student dashboard, teacher dashboard, quiz player, and analytics
- Rule-based adaptive difficulty engine based on the most recent 5 responses
- Teacher analytics summary and recent student result tracking
- Student score summaries, difficulty tracking, and chart-based analytics
- Notification workflow for quiz publication and score completion
- Automated backend test suite

## Adaptive logic

The current AI layer is an explainable rule-based adapter:

1. Start each student at difficulty level `1`
2. Inspect the last `5` responses in the active quiz
3. Compute recent success rate
4. Change difficulty using these rules:

- `>= 80%` recent success: move up one level
- `< 50%` recent success: move down one level
- `50%` to `< 80%`: keep the current level

Difficulty is bounded to:

- `1` = Easy
- `2` = Medium
- `3` = Hard

More detail is in [docs/AI_LOGIC.md](./docs/AI_LOGIC.md).

## Stack

- Backend: Django, Django REST Framework, SimpleJWT, SQLite
- Frontend: React 18, TypeScript, Axios, Chart.js

## Run locally

### Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Backend URLs:

- API: `http://localhost:8000/api/`
- Admin: `http://localhost:8000/admin/`

### Frontend

```bash
cd frontend
npm install
npm start
```

Frontend URL:

- App: `http://localhost:3000`

## Verification

### Backend tests

```bash
cd backend
venv\Scripts\python.exe manage.py test app.tests
```

### Frontend production build

```bash
cd frontend
npm run build
```

## Main flows

### Teacher

1. Register or log in as a teacher
2. Create a quiz
3. Add questions with difficulty levels and options
4. Publish the quiz
5. Review dashboard metrics, recent student scores, and notifications

### Student

1. Register or log in as a student
2. Open a published quiz
3. Answer adaptive questions
4. Complete the quiz and receive a score
5. Review analytics and difficulty progression

## Notes

- The current database is SQLite for local development. PostgreSQL is the next production-ready upgrade.
- The adaptive engine is rule-based today, which keeps it transparent and easy to validate before moving to ML-based prediction.
