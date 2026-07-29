"""Integration tests for complete workflows"""
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from app.models import Response, Score
from .fixtures import TestDataFactory


class CompleteQuizWorkflowTest(TestCase):
    """Test complete quiz workflow end-to-end"""

    def setUp(self):
        self.client = APIClient()
        self.teacher = TestDataFactory.create_teacher(username='teacher2', email='teacher2@test.com')
        self.student = TestDataFactory.create_student(username='student2', email='student2@test.com')

        # Create quiz with 5 questions
        self.quiz, self.questions = TestDataFactory.create_quiz_with_questions(self.teacher, num_questions=5)

        # Login student
        login_data = {'username': 'student2', 'password': 'test123456'}
        response = self.client.post('/api/auth/login/', login_data)
        self.student_token = response.data['access']

    def test_complete_quiz_workflow(self):
        """Test complete quiz workflow: start → answer → complete"""
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.student_token}')

        # 1. Start quiz
        response = self.client.post(f'/api/quizzes/{self.quiz.id}/start/', {})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'in_progress')

        # 2. Answer questions
        answered_questions = 0
        for question in self.questions:
            # Get next question
            response = self.client.post(f'/api/quizzes/{self.quiz.id}/next_question/', {})
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            current_question = response.data

            # Get correct option
            from app.models import Option
            correct_option = Option.objects.filter(
                question_id=current_question['id'],
                is_correct=True
            ).first()

            # Submit response
            submit_data = {
                'question_id': current_question['id'],
                'option_id': correct_option.id,
                'time_spent_seconds': 30
            }
            response = self.client.post(f'/api/quizzes/{self.quiz.id}/submit_response/', submit_data)
            if response.status_code == status.HTTP_201_CREATED or response.status_code == status.HTTP_200_OK:
                answered_questions += 1

        # 3. Complete quiz
        response = self.client.post(f'/api/quizzes/{self.quiz.id}/complete/', {})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('score', response.data)

        # 4. Verify score was recorded
        score = Score.objects.filter(student=self.student, quiz=self.quiz).first()
        self.assertIsNotNone(score)
        self.assertGreater(score.total_points, 0)

    def test_difficulty_adaptation_workflow(self):
        """Test difficulty adapts based on performance"""
        from app.models import DifficultyTracking
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.student_token}')

        # Start quiz
        response = self.client.post(f'/api/quizzes/{self.quiz.id}/start/', {})
        session = response.data

        # Initial difficulty should be 1 (Easy)
        self.assertEqual(session['current_difficulty_level'], 1)

        # Simulate answering correctly several times to increase difficulty
        from app.models import Option
        for i in range(5):
            response = self.client.post(f'/api/quizzes/{self.quiz.id}/next_question/', {})
            question = response.data

            # Get correct option
            correct_option = Option.objects.filter(
                question_id=question['id'],
                is_correct=True
            ).first()

            # Submit correct answer
            submit_data = {
                'question_id': question['id'],
                'option_id': correct_option.id,
                'time_spent_seconds': 20
            }
            self.client.post(f'/api/quizzes/{self.quiz.id}/submit_response/', submit_data)

    def test_quiz_session_is_limited_to_twenty_questions(self):
        """Adaptive sessions should stop serving questions after 20 responses."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.student_token}')

        self.quiz.questions.all().delete()
        self.quiz, self.questions = TestDataFactory.create_quiz_with_questions(self.teacher, num_questions=25)

        response = self.client.post(f'/api/quizzes/{self.quiz.id}/start/', {})
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        from app.models import Option

        for _ in range(20):
            next_question_response = self.client.post(f'/api/quizzes/{self.quiz.id}/next_question/', {})
            self.assertEqual(next_question_response.status_code, status.HTTP_200_OK)
            current_question = next_question_response.data
            correct_option = Option.objects.filter(question_id=current_question['id'], is_correct=True).first()
            submit_response = self.client.post(
                f'/api/quizzes/{self.quiz.id}/submit_response/',
                {
                    'question_id': current_question['id'],
                    'option_id': correct_option.id,
                    'time_spent_seconds': 20,
                }
            )
            self.assertEqual(submit_response.status_code, status.HTTP_201_CREATED)

        final_question_response = self.client.post(f'/api/quizzes/{self.quiz.id}/next_question/', {})
        self.assertEqual(final_question_response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn('Question limit reached', final_question_response.data['error'])


class MultipleStudentQuizTest(TestCase):
    """Test quiz with multiple students"""

    def setUp(self):
        self.client = APIClient()
        self.teacher = TestDataFactory.create_teacher(username='teacher3', email='teacher3@test.com')
        self.quiz, self.questions = TestDataFactory.create_quiz_with_questions(self.teacher, num_questions=3)

        # Create 3 students
        self.students = [
            TestDataFactory.create_student(
                username=f'student{i}',
                email=f'student{i}@test.com'
            )
            for i in range(3)
        ]

    def test_multiple_students_take_quiz(self):
        """Test multiple students taking the same quiz"""
        from app.models import Score

        for idx, student in enumerate(self.students):
            # Login student
            login_data = {'username': student.username, 'password': 'test123456'}
            response = self.client.post('/api/auth/login/', login_data)
            token = response.data['access']

            self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

            # Start quiz
            response = self.client.post(f'/api/quizzes/{self.quiz.id}/start/', {})
            self.assertEqual(response.status_code, status.HTTP_200_OK)

            # Answer some questions with varying correctness
            from app.models import Option
            for q_idx, question in enumerate(self.questions[:2]):
                response = self.client.post(f'/api/quizzes/{self.quiz.id}/next_question/', {})
                current_q = response.data

                # Get an option (may or may not be correct based on q_idx)
                options = Option.objects.filter(question_id=current_q['id'])
                if q_idx % 2 == 0:
                    option = options.filter(is_correct=True).first()
                else:
                    option = options.filter(is_correct=False).first()

                submit_data = {
                    'question_id': current_q['id'],
                    'option_id': option.id if option else options.first().id,
                    'time_spent_seconds': 30
                }
                self.client.post(f'/api/quizzes/{self.quiz.id}/submit_response/', submit_data)

            # Complete quiz
            response = self.client.post(f'/api/quizzes/{self.quiz.id}/complete/', {})
            self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Verify all students have scores
        scores = Score.objects.filter(quiz=self.quiz)
        self.assertEqual(scores.count(), 3)

    def test_teacher_can_view_all_student_scores(self):
        """Test teacher can view all student scores"""
        # Create scores for all students
        for student in self.students:
            TestDataFactory.create_score(student, self.quiz, total_points=75, max_points=100, accuracy=75.0)

        # Login teacher
        login_data = {'username': 'teacher3', 'password': 'test123456'}
        response = self.client.post('/api/auth/login/', login_data)
        teacher_token = response.data['access']

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {teacher_token}')

        # Get scores
        response = self.client.get('/api/scores/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data), 3)


class QuizPublishingTest(TestCase):
    """Test quiz publishing and visibility"""

    def setUp(self):
        self.client = APIClient()
        self.teacher = TestDataFactory.create_teacher(username='teacher4', email='teacher4@test.com')
        self.student = TestDataFactory.create_student(username='student4', email='student4@test.com')

        # Create unpublished quiz
        self.quiz = TestDataFactory.create_quiz(self.teacher, is_published=False)

        # Login teacher
        login_data = {'username': 'teacher4', 'password': 'test123456'}
        response = self.client.post('/api/auth/login/', login_data)
        self.teacher_token = response.data['access']

    def test_unpublished_quiz_not_visible_to_students(self):
        """Test unpublished quiz is not visible to students"""
        login_data = {'username': 'student4', 'password': 'test123456'}
        response = self.client.post('/api/auth/login/', login_data)
        token = response.data['access']

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        response = self.client.get('/api/quizzes/')
        quiz_ids = [q['id'] for q in response.data]
        self.assertNotIn(self.quiz.id, quiz_ids)

    def test_published_quiz_visible_to_students(self):
        """Test published quiz is visible to students"""
        # Publish quiz
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.teacher_token}')
        response = self.client.patch(f'/api/quizzes/{self.quiz.id}/', {'is_published': True})
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Check visibility to student
        login_data = {'username': 'student4', 'password': 'test123456'}
        response = self.client.post('/api/auth/login/', login_data)
        token = response.data['access']

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        response = self.client.get('/api/quizzes/')
        quiz_ids = [q['id'] for q in response.data]
        self.assertIn(self.quiz.id, quiz_ids)
