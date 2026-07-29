# Adaptive Quiz Application - Testing Guide

## 🧪 Testing Overview

This guide covers all levels of testing for the Adaptive Quiz Application:
- Unit Tests (Backend logic)
- Integration Tests (API endpoints)
- Frontend Tests (React components)
- End-to-End Tests (Full user flows)
- Performance Tests (Load & stress)

---

## ✅ Backend Testing

### Running Django Tests
```bash
cd backend
python manage.py test app.tests
```

### Running Specific Test Suite
```bash
# Test models only
python manage.py test app.tests.test_models

# Test views only
python manage.py test app.tests.test_views

# Test difficulty adapter
python manage.py test app.tests.test_difficulty_adapter
```

### Test Coverage
```bash
pip install coverage

coverage run --source='.' manage.py test
coverage report
coverage html  # Generate HTML report
```

---

## 🧪 Test Cases

### 1. Authentication Tests

**Test: User Registration**
```python
def test_user_registration(self):
    response = self.client.post('/api/auth/register/', {
        'username': 'testuser',
        'email': 'test@example.com',
        'password': 'securepass123',
        'password_confirm': 'securepass123',
        'role': 'student'
    })
    self.assertEqual(response.status_code, 201)
    self.assertTrue(User.objects.filter(username='testuser').exists())
```

**Test: User Login**
```python
def test_user_login(self):
    User.objects.create_user(
        username='testuser',
        password='pass123',
        role='student'
    )
    response = self.client.post('/api/auth/login/', {
        'username': 'testuser',
        'password': 'pass123'
    })
    self.assertEqual(response.status_code, 200)
    self.assertIn('access', response.data)
```

**Test: Token Refresh**
```python
def test_token_refresh(self):
    # Login first
    response = self.client.post('/api/auth/login/', {...})
    refresh = response.data['refresh']
    
    # Refresh token
    response = self.client.post('/api/auth/refresh/', {
        'refresh': refresh
    })
    self.assertEqual(response.status_code, 200)
    self.assertIn('access', response.data)
```

### 2. Quiz Management Tests

**Test: Create Quiz (Teacher Only)**
```python
def test_create_quiz_as_teacher(self):
    teacher = User.objects.create_user(
        username='teacher',
        password='pass123',
        role='teacher'
    )
    self.client.force_authenticate(user=teacher)
    
    response = self.client.post('/api/quizzes/', {
        'title': 'Math Test',
        'description': 'Basic Math',
    })
    self.assertEqual(response.status_code, 201)
```

**Test: Publish Quiz**
```python
def test_publish_quiz(self):
    quiz = Quiz.objects.create(
        title='Science Quiz',
        created_by=teacher,
        is_published=False
    )
    response = self.client.put(f'/api/quizzes/{quiz.id}/', {
        'is_published': True
    })
    self.assertEqual(response.status_code, 200)
    self.assertTrue(Quiz.objects.get(id=quiz.id).is_published)
```

**Test: Student Can Only See Published Quizzes**
```python
def test_student_sees_only_published(self):
    Quiz.objects.create(title='Draft', is_published=False, created_by=teacher)
    Quiz.objects.create(title='Published', is_published=True, created_by=teacher)
    
    self.client.force_authenticate(user=student)
    response = self.client.get('/api/quizzes/')
    
    self.assertEqual(len(response.data), 1)
    self.assertEqual(response.data[0]['title'], 'Published')
```

### 3. Adaptive Difficulty Tests

**Test: Difficulty Increases on High Success**
```python
def test_difficulty_increases(self):
    # Create 5 correct responses (80% success)
    for i in range(5):
        Response.objects.create(
            session=session,
            question=question,
            selected_option=correct_option,
            is_correct=True
        )
    
    DifficultyAdapter.update_tracking(student, quiz, question, True, 30)
    next_diff = DifficultyAdapter.get_next_difficulty(student, quiz)
    
    self.assertEqual(next_diff, 2)  # Should increase to Medium
```

**Test: Difficulty Decreases on Low Success**
```python
def test_difficulty_decreases(self):
    # Create 4 incorrect, 1 correct (20% success)
    for i in range(4):
        Response.objects.create(
            session=session,
            question=question,
            selected_option=wrong_option,
            is_correct=False
        )
    Response.objects.create(
        session=session,
        question=question,
        selected_option=correct_option,
        is_correct=True
    )
    
    next_diff = DifficultyAdapter.get_next_difficulty(student, quiz)
    
    self.assertEqual(next_diff, 1)  # Should decrease to Easy
```

### 4. Quiz Participation Tests

**Test: Start Quiz Session**
```python
def test_start_quiz_session(self):
    response = self.client.post(f'/api/quizzes/{quiz.id}/start/')
    
    self.assertEqual(response.status_code, 200)
    session = StudentQuizSession.objects.get(student=student, quiz=quiz)
    self.assertEqual(session.status, 'in_progress')
```

**Test: Submit Answer & Update Difficulty**
```python
def test_submit_answer(self):
    response = self.client.post(
        f'/api/quizzes/{quiz.id}/submit_response/',
        {
            'question_id': question.id,
            'option_id': correct_option.id,
            'time_spent_seconds': 30
        }
    )
    
    self.assertEqual(response.status_code, 201)
    self.assertTrue(Response.objects.filter(is_correct=True).exists())
```

**Test: Complete Quiz**
```python
def test_complete_quiz(self):
    # Submit some answers first
    self.client.post(f'/api/quizzes/{quiz.id}/submit_response/', {...})
    
    response = self.client.post(f'/api/quizzes/{quiz.id}/complete/')
    
    self.assertEqual(response.status_code, 200)
    session = StudentQuizSession.objects.get(student=student, quiz=quiz)
    self.assertEqual(session.status, 'completed')
```

---

## 🎨 Frontend Testing

### Setup Jest & React Testing Library
```bash
cd frontend
npm install --save-dev @testing-library/react @testing-library/jest-dom
```

### Component Tests

**Test: Login Component**
```javascript
import { render, screen, fireEvent } from '@testing-library/react';
import Login from '../pages/Login';

test('renders login form', () => {
  render(<Login />);
  expect(screen.getByText('Adaptive Quiz Application')).toBeInTheDocument();
});

test('submits login on form submit', async () => {
  render(<Login />);
  
  fireEvent.change(screen.getByLabelText('Username:'), {
    target: { value: 'testuser' }
  });
  fireEvent.change(screen.getByLabelText('Password:'), {
    target: { value: 'pass123' }
  });
  fireEvent.click(screen.getByText('Login'));
  
  // Assert login was called
});
```

**Test: Quiz Player Component**
```javascript
test('displays quiz questions', async () => {
  render(<QuizPlayer />);
  
  await waitFor(() => {
    expect(screen.getByText(/Sample Question/)).toBeInTheDocument();
  });
});

test('handles answer submission', async () => {
  render(<QuizPlayer />);
  
  const radioButton = screen.getByDisplayValue('Option 1');
  fireEvent.click(radioButton);
  fireEvent.click(screen.getByText('Next Question'));
  
  // Assert next question loads
});
```

### Run Frontend Tests
```bash
npm test

# Coverage report
npm test -- --coverage
```

---

## 🔗 Integration Tests

### API Integration Testing
```bash
pip install pytest-django

# Create pytest.ini
[pytest]
DJANGO_SETTINGS_MODULE = config.settings
python_files = tests.py test_*.py *_tests.py
```

**Test: Full Quiz Flow**
```python
def test_complete_quiz_flow():
    # 1. Register student
    student = User.objects.create_user(...)
    
    # 2. Create and publish quiz
    quiz = Quiz.objects.create(..., is_published=True)
    question = Question.objects.create(quiz=quiz, ...)
    
    # 3. Start quiz
    session = StudentQuizSession.objects.create(
        student=student, quiz=quiz, status='in_progress'
    )
    
    # 4. Get next question
    next_q = DifficultyAdapter.get_adaptive_questions(student, quiz)
    assert next_q.exists()
    
    # 5. Submit answer
    response = Response.objects.create(
        session=session,
        question=next_q[0],
        is_correct=True
    )
    
    # 6. Complete quiz
    score = Score.objects.create(
        student=student,
        quiz=quiz,
        total_points=10,
        max_points=10
    )
    session.status = 'completed'
    session.save()
    
    # Verify results
    assert Score.objects.filter(student=student, quiz=quiz).exists()
```

---

## 📊 Performance Testing

### Load Testing with Locust

**Create locustfile.py**
```python
from locust import HttpUser, task, between
import json

class QuizUser(HttpUser):
    wait_time = between(1, 5)
    
    def on_start(self):
        # Login
        response = self.client.post('/api/auth/login/', {
            'username': 'testuser',
            'password': 'pass123'
        })
        self.token = response.json()['access']
    
    @task
    def list_quizzes(self):
        headers = {'Authorization': f'Bearer {self.token}'}
        self.client.get('/api/quizzes/', headers=headers)
    
    @task
    def get_next_question(self):
        headers = {'Authorization': f'Bearer {self.token}'}
        self.client.post('/api/quizzes/1/next_question/', headers=headers)

class AdminUser(HttpUser):
    wait_time = between(2, 5)
    
    @task
    def create_quiz(self):
        self.client.post('/api/quizzes/', {
            'title': 'Load Test Quiz',
            'description': 'Testing'
        })
```

### Run Load Test
```bash
pip install locust

# Interactive mode
locust -f locustfile.py

# Headless mode
locust -f locustfile.py -u 100 -r 10 -t 10m --headless

# CSV output
locust -f locustfile.py --csv=results
```

### Performance Targets
- **Response Time**: < 200ms (95th percentile)
- **Throughput**: > 1000 requests/second
- **Error Rate**: < 0.1%
- **Concurrent Users**: 100+

---

## 🔐 Security Testing

### OWASP Top 10 Validation

**1. SQL Injection**
```python
def test_sql_injection_protection(self):
    response = self.client.get('/api/quizzes/?search=\'; DROP TABLE users; --')
    self.assertEqual(response.status_code, 200)
    # No SQL injection should occur
```

**2. Cross-Site Scripting (XSS)**
```javascript
test('escapes HTML in quiz titles', () => {
  const maliciousTitle = '<img src=x onerror="alert(1)">';
  render(<QuizCard title={maliciousTitle} />);
  
  // Verify the script didn't execute
  expect(screen.queryByText(/alert/)).not.toBeInTheDocument();
});
```

**3. CSRF Protection**
```python
def test_csrf_protection(self):
    response = self.client.post('/api/quizzes/', {}, HTTP_X_CSRFTOKEN='invalid')
    self.assertEqual(response.status_code, 403)
```

**4. Authentication Bypass**
```python
def test_unauthorized_access(self):
    response = self.client.get('/api/user/private/')
    self.assertEqual(response.status_code, 401)
```

---

## ✨ End-to-End Tests

### Cypress (Recommended)
```bash
npm install cypress --save-dev
npx cypress open
```

**E2E Test: Complete Quiz Flow**
```javascript
describe('Complete Quiz Flow', () => {
  it('allows student to take a quiz', () => {
    // Login
    cy.visit('/login');
    cy.get('input[name="username"]').type('student1');
    cy.get('input[name="password"]').type('pass123');
    cy.get('button').contains('Login').click();
    
    // Navigate to student dashboard
    cy.url().should('include', '/student-dashboard');
    
    // Click on quiz
    cy.get('.quiz-card').first().click();
    cy.url().should('include', '/quiz/');
    
    // Answer questions
    cy.get('input[type="radio"]').first().click();
    cy.get('button').contains('Next Question').click();
    
    // Verify multiple questions
    cy.get('h2').should('have.length.greaterThan', 1);
  });
});
```

### Run E2E Tests
```bash
npm run test:e2e

# Headless mode
npm run test:e2e -- --headless
```

---

## 📋 Testing Checklist

### Before Each Release
- [ ] All unit tests passing
- [ ] All integration tests passing
- [ ] Frontend component tests passing
- [ ] E2E tests for critical paths passing
- [ ] No console errors or warnings
- [ ] Load testing > 100 concurrent users
- [ ] Security scan completed
- [ ] Performance meets targets
- [ ] Database migrations tested
- [ ] No regressions in existing features

---

## 🆘 Debugging Tips

### Backend Debugging
```python
# Use pdb
import pdb; pdb.set_trace()

# Use Django debug toolbar
pip install django-debug-toolbar

# Check SQL queries
from django.db import connection
from django.test.utils import CaptureQueriesContext

with CaptureQueriesContext(connection) as ctx:
    # Code to test
    pass

print(ctx.captured_queries)
```

### Frontend Debugging
```javascript
// React DevTools
console.log('Component state:', this.state);

// Redux DevTools
// Install browser extension

// Network inspection
// Open DevTools -> Network tab
```

---

## 📚 Test Documentation

- [Django Testing Documentation](https://docs.djangoproject.com/en/4.2/topics/testing/)
- [React Testing Library](https://testing-library.com/react)
- [Cypress Documentation](https://docs.cypress.io/)
- [Locust Load Testing](https://locust.io/)

---

**Last Updated**: April 2026  
**Status**: Comprehensive Testing Framework  
**Maintained By**: QA Team
