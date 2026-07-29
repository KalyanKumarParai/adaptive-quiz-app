from django.test import TestCase

from app.difficulty_adapter import DifficultyAdapter
from app.models import DifficultyTracking, Option
from .fixtures import TestDataFactory


class DifficultyAdapterTests(TestCase):
    """Unit tests for adaptive difficulty scoring."""

    def setUp(self):
        self.teacher = TestDataFactory.create_teacher(username='teacher-adapt', email='teacher-adapt@test.com')
        self.student = TestDataFactory.create_student(username='student-adapt', email='student-adapt@test.com')
        self.quiz, self.questions = TestDataFactory.create_quiz_with_questions(self.teacher, num_questions=6)
        self.session = TestDataFactory.create_quiz_session(self.student, self.quiz)

    def _create_response(self, question, correct=True, time_spent=30):
        option = Option.objects.filter(question=question, is_correct=correct).first()
        if option is None:
            option = Option.objects.filter(question=question).exclude(is_correct=correct).first()

        response = TestDataFactory.create_response(
            self.session,
            question,
            option,
            is_correct=correct,
            time_spent=time_spent,
            points_earned=question.points if correct else 0,
        )
        DifficultyAdapter.update_tracking(self.student, self.quiz, question, correct, time_spent)
        return response

    def test_initial_difficulty_defaults_to_easy(self):
        self.assertEqual(DifficultyAdapter.get_next_difficulty(self.student, self.quiz), 1)

    def test_fast_correct_streak_promotes_difficulty(self):
        tracking = DifficultyTracking.objects.create(
            student=self.student,
            quiz=self.quiz,
            current_difficulty_level=1,
            success_rate_recent=0,
            total_responses=0,
            correct_responses=0,
            avg_time_spent=0,
        )

        for question in self.questions[:4]:
            question.difficulty_level = 2
            question.save(update_fields=['difficulty_level'])
            self._create_response(question, correct=True, time_spent=18)

        self.assertEqual(DifficultyAdapter.get_next_difficulty(self.student, self.quiz), 3)

    def test_repeated_incorrect_slow_answers_demote_difficulty(self):
        DifficultyTracking.objects.create(
            student=self.student,
            quiz=self.quiz,
            current_difficulty_level=3,
            success_rate_recent=80,
            total_responses=0,
            correct_responses=0,
            avg_time_spent=0,
        )

        for question in self.questions[:4]:
            question.difficulty_level = 3
            question.save(update_fields=['difficulty_level'])
            self._create_response(question, correct=False, time_spent=95)

        self.assertEqual(DifficultyAdapter.get_next_difficulty(self.student, self.quiz), 2)

    def test_mixed_performance_maintains_current_difficulty(self):
        DifficultyTracking.objects.create(
            student=self.student,
            quiz=self.quiz,
            current_difficulty_level=2,
            success_rate_recent=60,
            total_responses=0,
            correct_responses=0,
            avg_time_spent=0,
        )

        pattern = [
            (True, 30),
            (False, 35),
            (True, 40),
            (False, 25),
            (True, 38),
        ]
        for question, (correct, time_spent) in zip(self.questions, pattern):
            question.difficulty_level = 2
            question.save(update_fields=['difficulty_level'])
            self._create_response(question, correct=correct, time_spent=time_spent)

        self.assertEqual(DifficultyAdapter.get_next_difficulty(self.student, self.quiz), 2)

    def test_calculate_adaptation_score_rewards_strong_recent_performance(self):
        responses = []
        for question in self.questions[:3]:
            question.difficulty_level = 3
            question.save(update_fields=['difficulty_level'])
            responses.append(self._create_response(question, correct=True, time_spent=20))

        score = DifficultyAdapter.calculate_adaptation_score(list(reversed(responses)), avg_time_spent=20)
        self.assertGreaterEqual(score, DifficultyAdapter.PROMOTION_THRESHOLD)
