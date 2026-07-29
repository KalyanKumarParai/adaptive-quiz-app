from django.db.models import Avg
from .models import Response, DifficultyTracking, StudentQuizSession, Question


class DifficultyAdapter:
    """Adaptive difficulty algorithm using accuracy, speed, and streak signals."""

    RECENT_RESPONSES = 5  # Number of recent responses to consider
    PROMOTION_THRESHOLD = 72
    DEMOTION_THRESHOLD = 45
    FAST_RESPONSE_SECONDS = 25
    SLOW_RESPONSE_SECONDS = 75
    STREAK_BONUS = 6
    STRUGGLE_PENALTY = 8

    @staticmethod
    def update_tracking(student, quiz, question, is_correct, time_spent):
        """Update difficulty tracking after a response."""
        tracking, _ = DifficultyTracking.objects.get_or_create(
            student=student,
            quiz=quiz,
            defaults={
                'current_difficulty_level': question.difficulty_level,
                'success_rate_recent': 0,
                'total_responses': 0,
                'correct_responses': 0,
                'avg_time_spent': time_spent
            }
        )

        # Update tracking stats
        tracking.current_difficulty_level = question.difficulty_level
        tracking.total_responses += 1
        if is_correct:
            tracking.correct_responses += 1

        # Calculate recent success rate
        recent_responses = Response.objects.filter(
            session__student=student,
            session__quiz=quiz
        ).order_by('-answered_at')[:DifficultyAdapter.RECENT_RESPONSES]

        recent_correct = sum(1 for r in recent_responses if r.is_correct)
        recent_total = len(recent_responses)
        tracking.success_rate_recent = (recent_correct / recent_total * 100) if recent_total > 0 else 0

        # Average time spent
        if recent_responses:
            avg_time = recent_responses.aggregate(Avg('time_spent_seconds'))['time_spent_seconds__avg']
            tracking.avg_time_spent = int(avg_time) if avg_time else 0

        tracking.save()

    @staticmethod
    def get_next_difficulty(student, quiz):
        """Get next difficulty level based on composite recent performance."""
        try:
            tracking = DifficultyTracking.objects.get(student=student, quiz=quiz)
        except DifficultyTracking.DoesNotExist:
            return 1  # Start with easy

        recent_responses = list(
            Response.objects.filter(session__student=student, session__quiz=quiz)
            .select_related('question')
            .order_by('-answered_at')[:DifficultyAdapter.RECENT_RESPONSES]
        )

        score = DifficultyAdapter.calculate_adaptation_score(recent_responses, tracking.avg_time_spent)

        if score >= DifficultyAdapter.PROMOTION_THRESHOLD:
            next_difficulty = min(tracking.current_difficulty_level + 1, 3)
        elif score <= DifficultyAdapter.DEMOTION_THRESHOLD:
            next_difficulty = max(tracking.current_difficulty_level - 1, 1)
        else:
            next_difficulty = tracking.current_difficulty_level

        if tracking.current_difficulty_level != next_difficulty:
            tracking.current_difficulty_level = next_difficulty
            tracking.save(update_fields=['current_difficulty_level', 'updated_at'])

        return next_difficulty

    @staticmethod
    def calculate_adaptation_score(recent_responses, avg_time_spent=0):
        """Combine correctness, speed, and streak into a 0-100 adaptation score."""
        if not recent_responses:
            return 50

        total = len(recent_responses)
        correct = sum(1 for response in recent_responses if response.is_correct)
        accuracy_score = correct / total * 100

        response_times = [response.time_spent_seconds for response in recent_responses if response.time_spent_seconds is not None]
        average_time = sum(response_times) / len(response_times) if response_times else avg_time_spent
        speed_adjustment = DifficultyAdapter._get_speed_adjustment(average_time)
        streak_adjustment = DifficultyAdapter._get_streak_adjustment(recent_responses)
        difficulty_adjustment = DifficultyAdapter._get_difficulty_adjustment(recent_responses)

        composite_score = accuracy_score + speed_adjustment + streak_adjustment + difficulty_adjustment
        return max(0, min(100, round(composite_score, 2)))

    @staticmethod
    def _get_speed_adjustment(average_time):
        if average_time <= 0:
            return 0
        if average_time <= DifficultyAdapter.FAST_RESPONSE_SECONDS:
            return 8
        if average_time >= DifficultyAdapter.SLOW_RESPONSE_SECONDS:
            return -8
        if average_time <= 45:
            return 3
        if average_time >= 60:
            return -3
        return 0

    @staticmethod
    def _get_streak_adjustment(recent_responses):
        streak = 0
        for response in recent_responses:
            if response.is_correct:
                streak += 1
            else:
                break

        miss_streak = 0
        for response in recent_responses:
            if not response.is_correct:
                miss_streak += 1
            else:
                break

        if streak >= 3:
            return DifficultyAdapter.STREAK_BONUS
        if miss_streak >= 2:
            return -DifficultyAdapter.STRUGGLE_PENALTY
        return 0

    @staticmethod
    def _get_difficulty_adjustment(recent_responses):
        if not recent_responses:
            return 0

        avg_difficulty = sum(response.question.difficulty_level for response in recent_responses) / len(recent_responses)
        recent_accuracy = sum(1 for response in recent_responses if response.is_correct) / len(recent_responses) * 100

        if avg_difficulty >= 2.5 and recent_accuracy >= 70:
            return 4
        if avg_difficulty <= 1.5 and recent_accuracy < 50:
            return -4
        return 0

    @staticmethod
    def get_adaptive_questions(student, quiz, count=1):
        """Get next questions adapted to student's current difficulty"""
        difficulty = DifficultyAdapter.get_next_difficulty(student, quiz)

        # Get already answered question IDs from this quiz
        session = StudentQuizSession.objects.filter(
            student=student,
            quiz=quiz,
            status__in=['in_progress', 'completed']
        ).first()

        answered_ids = []
        if session:
            answered_ids = Response.objects.filter(
                session=session
            ).values_list('question_id', flat=True)

        # Try to get questions at adapted difficulty
        questions = Question.objects.filter(
            quiz=quiz,
            difficulty_level=difficulty
        ).exclude(id__in=answered_ids)[:count]

        # If not enough questions at adapted difficulty, fall back to other difficulties
        if questions.count() < count:
            questions = Question.objects.filter(
                quiz=quiz
            ).exclude(id__in=answered_ids)[:count]

        return questions

    @staticmethod
    def get_performance_summary(student, quiz):
        """Get performance summary for analytics"""
        try:
            tracking = DifficultyTracking.objects.get(student=student, quiz=quiz)
        except DifficultyTracking.DoesNotExist:
            return None

        total_responses = tracking.total_responses
        correct_responses = tracking.correct_responses
        accuracy = (correct_responses / total_responses * 100) if total_responses > 0 else 0

        return {
            'student_id': student.id,
            'student_username': student.username,
            'quiz_id': quiz.id,
            'quiz_title': quiz.title,
            'total_responses': total_responses,
            'correct_responses': correct_responses,
            'accuracy': round(accuracy, 2),
            'success_rate_recent': round(tracking.success_rate_recent, 2),
            'current_difficulty_level': tracking.current_difficulty_level,
            'avg_time_spent': tracking.avg_time_spent,
        }
