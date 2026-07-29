# Short Documentation

## Project Title
Adaptive Quiz App

## Project Objective
The purpose of this project is to build a web-based quiz system that adjusts question difficulty based on student performance. The application helps improve engagement, personalized learning, and performance tracking.

## Main Features
- student and teacher login
- quiz creation and publishing
- multiple-choice question support
- automatic grading
- adaptive difficulty based on performance
- student analytics dashboard
- teacher dashboard
- notifications for quiz events
- responsive web interface

## Technology Used

### Backend
- Django
- Django REST Framework
- SimpleJWT
- SQLite

### Frontend
- React
- TypeScript
- Axios
- Chart.js

## Database Models
The system uses these main models:
- CustomUser
- Quiz
- Question
- Option
- StudentQuizSession
- Response
- Score
- DifficultyTracking
- Notification

## AI-Based Difficulty Adjustment
The project applies an AI-style adaptive algorithm to adjust quiz difficulty in real time.

The system checks:
- recent accuracy
- response time
- correct answer streaks
- wrong answer streaks

Then it decides whether the next question should be:
- easy
- medium
- hard

## Question Bank Logic
- 60 total questions in the bank
- 20 easy
- 20 medium
- 20 hard
- each student attempt gets 20 questions only
- difficulty changes according to performance during the quiz

## User Roles

### Teacher
- create quizzes
- add questions and options
- publish quizzes
- monitor results

### Student
- take published quizzes
- receive adaptive questions
- view score and analytics

## API Modules
- authentication
- quiz management
- question management
- session tracking
- score tracking
- adaptive difficulty tracking
- notifications

## Testing Status
- backend tests are passing
- frontend production build is successful

## Conclusion
This project successfully implements a full-stack adaptive quiz platform with secure login, quiz management, automatic grading, performance analytics, and AI-style difficulty adjustment based on student performance.
