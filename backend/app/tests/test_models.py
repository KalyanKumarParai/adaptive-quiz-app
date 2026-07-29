"""Model tests"""
from django.test import TestCase
from django.contrib.auth import get_user_model
from app.models import Quiz, Question, Option, StudentQuizSession, Response, Score, DifficultyTracking, Notification
from .fixtures import TestDataFactory

User = get_user_model()


class UserModelTests(TestCase):
    """Test CustomUser model"""

    def test_create_student_user(self):
        """Test creating a student user"""
        user = TestDataFactory.create_student()
        self.assertEqual(user.username, 'student1')
        self.assertEqual(user.role, 'student')
        self.assertTrue(user.check_password('test123456'))

    def test_create_teacher_user(self):
        """Test creating a teacher user"""
        user = TestDataFactory.create_teacher()
        self.assertEqual(user.username, 'teacher1')
        self.assertEqual(user.role, 'teacher')

    def test_user_str(self):
        """Test user string representation"""
        user = TestDataFactory.create_student()
        self.assertEqual(str(user), 'student1 (student)')


class QuizModelTests(TestCase):
    """Test Quiz model"""

    def setUp(self):
        self.teacher = TestDataFactory.create_teacher()

    def test_create_quiz(self):
        """Test creating a quiz"""
        quiz = TestDataFactory.create_quiz(self.teacher)
        self.assertEqual(quiz.title, 'Test Quiz')
        self.assertEqual(quiz.created_by, self.teacher)
        self.assertFalse(quiz.is_published)

    def test_quiz_str(self):
        """Test quiz string representation"""
        quiz = TestDataFactory.create_quiz(self.teacher, title='Python Basics')
        self.assertEqual(str(quiz), 'Python Basics')

    def test_quiz_question_count(self):
        """Test quiz question count"""
        quiz = TestDataFactory.create_quiz(self.teacher)
        TestDataFactory.create_question(quiz)
        TestDataFactory.create_question(quiz)
        self.assertEqual(quiz.questions.count(), 2)


class QuestionModelTests(TestCase):
    """Test Question model"""

    def setUp(self):
        self.teacher = TestDataFactory.create_teacher()
        self.quiz = TestDataFactory.create_quiz(self.teacher)

    def test_create_question(self):
        """Test creating a question"""
        question = TestDataFactory.create_question(
            self.quiz,
            text='What is Python?',
            difficulty_level=2,
            points=20
        )
        self.assertEqual(question.text, 'What is Python?')
        self.assertEqual(question.difficulty_level, 2)
        self.assertEqual(question.points, 20)

    def test_question_str(self):
        """Test question string representation"""
        question = TestDataFactory.create_question(self.quiz)
        self.assertIn(self.quiz.title, str(question))
        self.assertIn('Level', str(question))


class OptionModelTests(TestCase):
    """Test Option model"""

    def setUp(self):
        self.teacher = TestDataFactory.create_teacher()
        self.quiz = TestDataFactory.create_quiz(self.teacher)
        self.question = TestDataFactory.create_question(self.quiz)

    def test_create_options(self):
        """Test creating options"""
        options = TestDataFactory.create_options(
            self.question,
            option_texts=['Option A', 'Option B', 'Option C', 'Option D'],
            correct_index=0
        )
        self.assertEqual(len(options), 4)
        self.assertTrue(options[0].is_correct)
        self.assertFalse(options[1].is_correct)

    def test_only_one_correct_option(self):
        """Test only one option is correct"""
        TestDataFactory.create_options(self.question, correct_index=2)
        correct_count = Option.objects.filter(question=self.question, is_correct=True).count()
        self.assertEqual(correct_count, 1)


class StudentQuizSessionModelTests(TestCase):
    """Test StudentQuizSession model"""

    def setUp(self):
        self.student = TestDataFactory.create_student()
        self.teacher = TestDataFactory.create_teacher()
        self.quiz = TestDataFactory.create_quiz(self.teacher)

    def test_create_session(self):
        """Test creating a quiz session"""
        session = TestDataFactory.create_quiz_session(self.student, self.quiz)
        self.assertEqual(session.status, 'in_progress')
        self.assertEqual(session.student, self.student)

    def test_unique_session_per_student_quiz(self):
        """Test only one session per student per quiz"""
        TestDataFactory.create_quiz_session(self.student, self.quiz)
        with self.assertRaises(Exception):
            TestDataFactory.create_quiz_session(self.student, self.quiz)


class ResponseModelTests(TestCase):
    """Test Response model"""

    def setUp(self):
        self.student = TestDataFactory.create_student()
        self.teacher = TestDataFactory.create_teacher()
        self.quiz = TestDataFactory.create_quiz(self.teacher)
        self.question = TestDataFactory.create_question(self.quiz)
        self.option = TestDataFactory.create_options(self.question)[0]
        self.session = TestDataFactory.create_quiz_session(self.student, self.quiz)

    def test_create_response(self):
        """Test creating a response"""
        response = TestDataFactory.create_response(
            self.session,
            self.question,
            self.option,
            is_correct=True,
            time_spent=45,
            points_earned=10
        )
        self.assertTrue(response.is_correct)
        self.assertEqual(response.points_earned, 10)

    def test_response_str(self):
        """Test response string representation"""
        response = TestDataFactory.create_response(
            self.session,
            self.question,
            self.option
        )
        self.assertIn(self.student.username, str(response))


class ScoreModelTests(TestCase):
    """Test Score model"""

    def setUp(self):
        self.student = TestDataFactory.create_student()
        self.teacher = TestDataFactory.create_teacher()
        self.quiz = TestDataFactory.create_quiz(self.teacher)

    def test_create_score(self):
        """Test creating a score"""
        score = TestDataFactory.create_score(
            self.student,
            self.quiz,
            total_points=85,
            max_points=100,
            accuracy=85.0
        )
        self.assertEqual(score.total_points, 85)
        self.assertEqual(score.accuracy, 85.0)

    def test_score_str(self):
        """Test score string representation"""
        score = TestDataFactory.create_score(self.student, self.quiz)
        self.assertIn(self.student.username, str(score))
        self.assertIn(self.quiz.title, str(score))


class DifficultyTrackingModelTests(TestCase):
    """Test DifficultyTracking model"""

    def setUp(self):
        self.student = TestDataFactory.create_student()
        self.teacher = TestDataFactory.create_teacher()
        self.quiz = TestDataFactory.create_quiz(self.teacher)

    def test_create_difficulty_tracking(self):
        """Test creating difficulty tracking"""
        tracking = TestDataFactory.create_difficulty_tracking(
            self.student,
            self.quiz,
            difficulty_level=2,
            success_rate=75.0
        )
        self.assertEqual(tracking.current_difficulty_level, 2)
        self.assertEqual(tracking.success_rate_recent, 75.0)

    def test_difficulty_tracking_str(self):
        """Test difficulty tracking string representation"""
        tracking = TestDataFactory.create_difficulty_tracking(self.student, self.quiz)
        self.assertIn(self.student.username, str(tracking))
        self.assertIn('Level', str(tracking))


class NotificationModelTests(TestCase):
    """Test Notification model"""

    def setUp(self):
        self.student = TestDataFactory.create_student()
        self.teacher = TestDataFactory.create_teacher()
        self.quiz = TestDataFactory.create_quiz(self.teacher)

    def test_create_notification(self):
        """Test creating a notification"""
        notification = TestDataFactory.create_notification(
            self.student,
            notification_type='quiz_published',
            title='New Quiz'
        )
        self.assertEqual(notification.recipient, self.student)
        self.assertFalse(notification.is_read)

    def test_notification_str(self):
        """Test notification string representation"""
        notification = TestDataFactory.create_notification(self.student, title='Test Notification')
        self.assertIn(self.student.username, str(notification))
