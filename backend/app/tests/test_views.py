"""API endpoint tests for all viewsets"""
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from django.contrib.auth import get_user_model
from app.models import Quiz, Question, Option, StudentQuizSession, Response, Score
from .fixtures import TestDataFactory

User = get_user_model()


class AuthenticationAPITests(TestCase):
    """Test authentication endpoints"""

    def setUp(self):
        self.client = APIClient()
        self.register_url = '/api/auth/register/'
        self.login_url = '/api/auth/login/'

    def test_user_registration(self):
        """Test user registration"""
        data = {
            'username': 'newuser',
            'email': 'new@test.com',
            'password': 'test123456',
            'password_confirm': 'test123456',
            'role': 'student'
        }
        response = self.client.post(self.register_url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('user', response.data)

    def test_registration_password_mismatch(self):
        """Test registration fails with mismatched passwords"""
        data = {
            'username': 'newuser',
            'email': 'new@test.com',
            'password': 'test123456',
            'password_confirm': 'different',
            'role': 'student'
        }
        response = self.client.post(self.register_url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_user_login(self):
        """Test user login"""
        teacher = TestDataFactory.create_teacher()
        data = {'username': 'teacher1', 'password': 'test123456'}
        response = self.client.post(self.login_url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)

    def test_login_with_wrong_password(self):
        """Test login fails with wrong password"""
        teacher = TestDataFactory.create_teacher()
        data = {'username': 'teacher1', 'password': 'wrongpassword'}
        response = self.client.post(self.login_url, data)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class QuizAPITests(TestCase):
    """Test quiz management endpoints"""

    def setUp(self):
        self.client = APIClient()
        self.teacher = TestDataFactory.create_teacher()
        self.student = TestDataFactory.create_student()
        self.quiz_url = '/api/quizzes/'

        # Login teacher
        login_data = {'username': 'teacher1', 'password': 'test123456'}
        response = self.client.post('/api/auth/login/', login_data)
        self.teacher_token = response.data['access']

    def test_teacher_can_create_quiz(self):
        """Test teacher can create quiz"""
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.teacher_token}')
        data = {
            'title': 'Math Quiz',
            'description': 'Basic math questions'
        }
        response = self.client.post(self.quiz_url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['title'], 'Math Quiz')

    def test_student_cannot_create_quiz(self):
        """Test student cannot create quiz"""
        login_data = {'username': 'student1', 'password': 'test123456'}
        response = self.client.post('/api/auth/login/', login_data)
        student_token = response.data['access']

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {student_token}')
        data = {
            'title': 'Math Quiz',
            'description': 'Basic math questions'
        }
        response = self.client.post(self.quiz_url, data)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_list_quizzes(self):
        """Test listing quizzes"""
        TestDataFactory.create_quiz(self.teacher, is_published=True)
        TestDataFactory.create_quiz(self.teacher, is_published=True)

        response = self.client.get(self.quiz_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data), 2)

    def test_delete_quiz(self):
        """Test deleting a quiz"""
        quiz = TestDataFactory.create_quiz(self.teacher)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.teacher_token}')
        response = self.client.delete(f'{self.quiz_url}{quiz.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)


class UserProfileAPITests(TestCase):
    """Test profile retrieval and updates"""

    def setUp(self):
        self.client = APIClient()
        self.student = TestDataFactory.create_student()
        response = self.client.post('/api/auth/login/', {'username': 'student1', 'password': 'test123456'})
        self.student_token = response.data['access']
        self.profile_url = '/api/users/me/'

    def test_get_profile(self):
        """Authenticated users can fetch their profile"""
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.student_token}')
        response = self.client.get(self.profile_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['username'], self.student.username)

    def test_update_profile(self):
        """Authenticated users can update their own profile"""
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.student_token}')
        response = self.client.patch(
            self.profile_url,
            {'first_name': 'Kalyan', 'last_name': 'User', 'email': 'updated@test.com'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.student.refresh_from_db()
        self.assertEqual(self.student.first_name, 'Kalyan')
        self.assertEqual(self.student.last_name, 'User')
        self.assertEqual(self.student.email, 'updated@test.com')


class QuestionAPITests(TestCase):
    """Test question management endpoints"""

    def setUp(self):
        self.client = APIClient()
        self.teacher = TestDataFactory.create_teacher()
        self.quiz = TestDataFactory.create_quiz(self.teacher)
        self.question_url = '/api/questions/'

        login_data = {'username': 'teacher1', 'password': 'test123456'}
        response = self.client.post('/api/auth/login/', login_data)
        self.teacher_token = response.data['access']

    def test_create_question_with_options(self):
        """Test creating a question with options"""
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.teacher_token}')
        data = {
            'quiz': self.quiz.id,
            'text': 'What is 2+2?',
            'difficulty_level': 1,
            'points': 10,
            'order': 1,
            'options': [
                {'text': '4', 'is_correct': True},
                {'text': '5', 'is_correct': False},
                {'text': '6', 'is_correct': False},
                {'text': '7', 'is_correct': False},
            ]
        }
        response = self.client.post(self.question_url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(response.data['options']), 4)

    def test_list_questions_by_quiz(self):
        """Test listing questions for a quiz"""
        question = TestDataFactory.create_question(self.quiz)
        TestDataFactory.create_options(question)

        response = self.client.get(f'{self.question_url}?quiz_id={self.quiz.id}')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreater(len(response.data), 0)


class QuizParticipationTests(TestCase):
    """Test student quiz participation"""

    def setUp(self):
        self.client = APIClient()
        self.teacher = TestDataFactory.create_teacher()
        self.student = TestDataFactory.create_student()
        self.quiz, self.questions = TestDataFactory.create_quiz_with_questions(self.teacher, num_questions=3)

        login_data = {'username': 'student1', 'password': 'test123456'}
        response = self.client.post('/api/auth/login/', login_data)
        self.student_token = response.data['access']

    def test_student_can_start_quiz(self):
        """Test student can start quiz"""
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.student_token}')
        response = self.client.post(f'/api/quizzes/{self.quiz.id}/start/', {})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'in_progress')

    def test_get_next_question(self):
        """Test getting next question"""
        session = TestDataFactory.create_quiz_session(self.student, self.quiz)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.student_token}')
        response = self.client.post(f'/api/quizzes/{self.quiz.id}/next_question/', {})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('text', response.data)
        self.assertIn('options', response.data)

    def test_submit_response(self):
        """Test submitting a quiz response"""
        session = TestDataFactory.create_quiz_session(self.student, self.quiz)
        question = self.questions[0]
        correct_option = Option.objects.filter(question=question, is_correct=True).first()

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.student_token}')
        data = {
            'question_id': question.id,
            'option_id': correct_option.id,
            'time_spent_seconds': 30
        }
        response = self.client.post(f'/api/quizzes/{self.quiz.id}/submit_response/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data['is_correct'])

    def test_complete_quiz(self):
        """Test completing a quiz"""
        session = TestDataFactory.create_quiz_session(self.student, self.quiz)
        question = self.questions[0]
        option = Option.objects.filter(question=question).first()

        # Submit response
        Response.objects.create(
            session=session,
            question=question,
            selected_option=option,
            is_correct=True,
            time_spent_seconds=30,
            points_earned=10
        )

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.student_token}')
        response = self.client.post(f'/api/quizzes/{self.quiz.id}/complete/', {})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'], 'Quiz completed successfully')


class NotificationAPITests(TestCase):
    """Test notification system"""

    def setUp(self):
        self.client = APIClient()
        self.student = TestDataFactory.create_student()
        self.notification_url = '/api/notifications/'

        login_data = {'username': 'student1', 'password': 'test123456'}
        response = self.client.post('/api/auth/login/', login_data)
        self.student_token = response.data['access']

    def test_get_student_notifications(self):
        """Test student can view their notifications"""
        notification = TestDataFactory.create_notification(
            self.student,
            notification_type='quiz_published',
            title='New Quiz Available'
        )

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.student_token}')
        response = self.client.get(self.notification_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreater(len(response.data), 0)

    def test_mark_notification_as_read(self):
        """Test marking notification as read"""
        notification = TestDataFactory.create_notification(self.student)

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.student_token}')
        response = self.client.post(f'{self.notification_url}{notification.id}/mark_as_read/', {})
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_unread_count(self):
        """Test getting unread notification count"""
        TestDataFactory.create_notification(self.student)
        TestDataFactory.create_notification(self.student)

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.student_token}')
        response = self.client.get(f'{self.notification_url}unread_count/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['unread_count'], 2)
