from django.db.models import Count, Avg, Q
from .models import Score, Response, StudentQuizSession, DifficultyTracking, Quiz, CustomUser


class AnalyticsService:
    """Analytics calculation service for dashboards"""

    @staticmethod
    def get_student_performance(student, quiz=None):
        """Get comprehensive performance metrics for a student"""
        scores_query = Score.objects.filter(student=student)
        if quiz:
            scores_query = scores_query.filter(quiz=quiz)

        if not scores_query.exists():
            return None

        all_scores = scores_query.all()
        total_quizzes = len(all_scores)
        avg_accuracy = all_scores.aggregate(Avg('accuracy'))['accuracy__avg'] or 0
        total_points = sum(s.total_points for s in all_scores)
        max_points = sum(s.max_points for s in all_scores)

        return {
            'student_id': student.id,
            'student_username': student.username,
            'total_quizzes_completed': total_quizzes,
            'average_accuracy': round(avg_accuracy, 2),
            'total_points': total_points,
            'max_points': max_points,
            'overall_accuracy': round((total_points / max_points * 100) if max_points > 0 else 0, 2),
        }

    @staticmethod
    def get_quiz_statistics(quiz):
        """Get statistics for a specific quiz"""
        sessions = StudentQuizSession.objects.filter(quiz=quiz, status='completed')
        scores = Score.objects.filter(quiz=quiz)

        if not scores.exists():
            return None

        total_students = sessions.count()
        scores_data = scores.all()
        avg_accuracy = scores_data.aggregate(Avg('accuracy'))['accuracy__avg'] or 0
        avg_score = scores_data.aggregate(Avg('total_points'))['total_points__avg'] or 0

        return {
            'quiz_id': quiz.id,
            'quiz_title': quiz.title,
            'total_students': total_students,
            'average_accuracy': round(avg_accuracy, 2),
            'average_score': round(avg_score, 2),
            'completion_rate': round((total_students / len(StudentQuizSession.objects.filter(quiz=quiz))) * 100, 2),
        }

    @staticmethod
    def get_class_analytics(teacher):
        """Get analytics for all quizzes created by a teacher"""
        quizzes = Quiz.objects.filter(created_by=teacher)

        analytics_data = {
            'teacher_id': teacher.id,
            'teacher_username': teacher.username,
            'total_quizzes': quizzes.count(),
            'quizzes': []
        }

        for quiz in quizzes:
            quiz_stats = AnalyticsService.get_quiz_statistics(quiz)
            if quiz_stats:
                analytics_data['quizzes'].append(quiz_stats)

        return analytics_data

    @staticmethod
    def get_difficulty_progression(student, quiz):
        """Get difficulty level progression for a student in a quiz"""
        try:
            tracking = DifficultyTracking.objects.get(student=student, quiz=quiz)
        except DifficultyTracking.DoesNotExist:
            return None

        responses = Response.objects.filter(
            session__student=student,
            session__quiz=quiz
        ).select_related('question').order_by('answered_at')

        progression = {
            'student_id': student.id,
            'quiz_id': quiz.id,
            'current_level': tracking.current_difficulty_level,
            'total_responses': tracking.total_responses,
            'success_rate': round(tracking.success_rate_recent, 2),
            'responses_timeline': []
        }

        for response in responses:
            progression['responses_timeline'].append({
                'question_difficulty': response.question.difficulty_level,
                'is_correct': response.is_correct,
                'time_spent': response.time_spent_seconds,
                'points_earned': response.points_earned,
                'timestamp': response.answered_at.isoformat(),
            })

        return progression

    @staticmethod
    def get_top_performers(quiz, limit=10):
        """Get top performing students for a quiz"""
        scores = Score.objects.filter(quiz=quiz).select_related('student').order_by('-accuracy', '-total_points')[:limit]

        performers = []
        for score in scores:
            performers.append({
                'rank': len(performers) + 1,
                'student_username': score.student.username,
                'accuracy': round(score.accuracy, 2),
                'total_points': score.total_points,
                'max_points': score.max_points,
                'completed_at': score.completed_at.isoformat(),
            })

        return performers

    @staticmethod
    def get_low_performers(quiz, limit=10):
        """Get struggling students for a quiz"""
        scores = Score.objects.filter(quiz=quiz).select_related('student').order_by('accuracy', 'total_points')[:limit]

        performers = []
        for score in scores:
            performers.append({
                'student_username': score.student.username,
                'accuracy': round(score.accuracy, 2),
                'total_points': score.total_points,
                'max_points': score.max_points,
                'completed_at': score.completed_at.isoformat(),
            })

        return performers

    @staticmethod
    def get_common_mistakes(quiz):
        """Identify which questions students struggle with most"""
        responses = Response.objects.filter(
            session__quiz=quiz
        ).select_related('question').values('question__id', 'question__text').annotate(
            total_attempts=Count('id'),
            correct_attempts=Count('id', filter=Q(is_correct=True))
        ).order_by('correct_attempts')

        mistakes = []
        for resp in responses:
            mistake_rate = ((resp['total_attempts'] - resp['correct_attempts']) / resp['total_attempts'] * 100) if resp['total_attempts'] > 0 else 0
            mistakes.append({
                'question_id': resp['question__id'],
                'question_text': resp['question__text'],
                'total_attempts': resp['total_attempts'],
                'mistake_rate': round(mistake_rate, 2),
            })

        return sorted(mistakes, key=lambda x: x['mistake_rate'], reverse=True)
