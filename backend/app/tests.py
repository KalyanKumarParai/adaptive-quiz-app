from django.test import TestCase
from django.contrib.auth import get_user_model
from app.models import (
    Quiz, Question, Option, StudentQuizSession, Response, DifficultyTracking
)
from app.difficulty_adapter import DifficultyAdapter

User = get_user_model()


class DifficultyAdapterTests(TestCase):
    """Test cases for the difficulty adaptation algorithm"""

    def setUp(self):
        """Set up test data"""
        # Create test users
        self.teacher = User.objects.create_user(
            username='teacher1',
            password='pass123',
            role='teacher'
        )
        self.student = User.objects.create_user(
            username='student1',
            password='pass123',
            role='student'
        )

        # Create test quiz
        self.quiz = Quiz.objects.create(
            title='Test Quiz',
            created_by=self.teacher,
            is_published=True
        )

        # Create questions with different difficulty levels
        self.easy_questions = []
        self.medium_questions = []
        self.hard_questions = []

        for i in range(3):
            q = Question.objects.create(
                quiz=self.quiz,
                text=f'Easy Question {i+1}',
                difficulty_level=1,
                points=1
            )
            self.easy_questions.append(q)
            Option.objects.create(question=q, text='Wrong', is_correct=False, order=1)
            Option.objects.create(question=q, text='Correct', is_correct=True, order=2)

        for i in range(3):
            q = Question.objects.create(
                quiz=self.quiz,
                text=f'Medium Question {i+1}',
                difficulty_level=2,
                points=2
            )
            self.medium_questions.append(q)
            Option.objects.create(question=q, text='Wrong', is_correct=False, order=1)
            Option.objects.create(question=q, text='Correct', is_correct=True, order=2)

        for i in range(3):
            q = Question.objects.create(
                quiz=self.quiz,
                text=f'Hard Question {i+1}',
                difficulty_level=3,
                points=3
            )
            self.hard_questions.append(q)
            Option.objects.create(question=q, text='Wrong', is_correct=False, order=1)
            Option.objects.create(question=q, text='Correct', is_correct=True, order=2)

        # Create a session
        self.session = StudentQuizSession.objects.create(
            student=self.student,
            quiz=self.quiz,
            status='in_progress'
        )

    def test_initial_difficulty_is_easy(self):
        """Test that initial difficulty level is 1 (Easy)"""
        difficulty = DifficultyAdapter.get_next_difficulty(self.student, self.quiz)
        self.assertEqual(difficulty, 1)

    def test_difficulty_increases_with_high_success_rate(self):
        """Test that difficulty increases when success rate >= 80%"""
        # Create tracking with high success rate
        tracking = DifficultyTracking.objects.create(
            student=self.student,
            quiz=self.quiz,
            current_difficulty_level=1,
            success_rate_recent=100.0,
            total_responses=5,
            correct_responses=5
        )

        # Next difficulty should be increased to 2
        difficulty = DifficultyAdapter.get_next_difficulty(self.student, self.quiz)
        self.assertEqual(difficulty, 2)

    def test_difficulty_decreases_with_low_success_rate(self):
        """Test that difficulty decreases when success rate < 50%"""
        # Create tracking with low success rate
        tracking = DifficultyTracking.objects.create(
            student=self.student,
            quiz=self.quiz,
            current_difficulty_level=3,
            success_rate_recent=20.0,
            total_responses=5,
            correct_responses=1
        )

        # Next difficulty should be decreased to 2
        difficulty = DifficultyAdapter.get_next_difficulty(self.student, self.quiz)
        self.assertEqual(difficulty, 2)

    def test_difficulty_maintains_with_medium_success_rate(self):
        """Test that difficulty stays same for 50-80% success rate"""
        # Create tracking with medium success rate
        tracking = DifficultyTracking.objects.create(
            student=self.student,
            quiz=self.quiz,
            current_difficulty_level=2,
            success_rate_recent=65.0,
            total_responses=5,
            correct_responses=3
        )

        # Next difficulty should be maintained at 2
        difficulty = DifficultyAdapter.get_next_difficulty(self.student, self.quiz)
        self.assertEqual(difficulty, 2)

    def test_difficulty_never_exceeds_3(self):
        """Test that difficulty never goes above level 3"""
        # Create tracking at max level with high success
        tracking = DifficultyTracking.objects.create(
            student=self.student,
            quiz=self.quiz,
            current_difficulty_level=3,
            success_rate_recent=95.0,
            total_responses=5,
            correct_responses=5
        )

        # Next difficulty should remain at 3
        difficulty = DifficultyAdapter.get_next_difficulty(self.student, self.quiz)
        self.assertEqual(difficulty, 3)

    def test_difficulty_never_goes_below_1(self):
        """Test that difficulty never goes below level 1"""
        # Create tracking at min level with low success
        tracking = DifficultyTracking.objects.create(
            student=self.student,
            quiz=self.quiz,
            current_difficulty_level=1,
            success_rate_recent=10.0,
            total_responses=5,
            correct_responses=0
        )

        # Next difficulty should remain at 1
        difficulty = DifficultyAdapter.get_next_difficulty(self.student, self.quiz)
        self.assertEqual(difficulty, 1)

    def test_update_tracking_records_correct_answer(self):
        """Test that tracking correctly records correct answers"""
        question = self.easy_questions[0]
        DifficultyAdapter.update_tracking(self.student, self.quiz, question, True, 15)

        tracking = DifficultyTracking.objects.get(student=self.student, quiz=self.quiz)
        self.assertEqual(tracking.total_responses, 1)
        self.assertEqual(tracking.correct_responses, 1)
        self.assertEqual(tracking.success_rate_recent, 100.0)

    def test_update_tracking_records_incorrect_answer(self):
        """Test that tracking correctly records incorrect answers"""
        question = self.easy_questions[0]
        DifficultyAdapter.update_tracking(self.student, self.quiz, question, False, 15)

        tracking = DifficultyTracking.objects.get(student=self.student, quiz=self.quiz)
        self.assertEqual(tracking.total_responses, 1)
        self.assertEqual(tracking.correct_responses, 0)
        self.assertEqual(tracking.success_rate_recent, 0.0)

    def test_performance_summary_calculation(self):
        """Test that performance summary calculates correctly"""
        tracking = DifficultyTracking.objects.create(
            student=self.student,
            quiz=self.quiz,
            current_difficulty_level=2,
            success_rate_recent=75.0,
            total_responses=10,
            correct_responses=7
        )

        summary = DifficultyAdapter.get_performance_summary(self.student, self.quiz)
        self.assertEqual(summary['total_responses'], 10)
        self.assertEqual(summary['correct_responses'], 7)
        self.assertEqual(summary['accuracy'], 70.0)
