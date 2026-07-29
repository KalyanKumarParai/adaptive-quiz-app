"""Reusable test fixtures and test data"""
from django.contrib.auth import get_user_model
from app.models import Quiz, Question, Option, StudentQuizSession, Response, Score, DifficultyTracking, Notification

User = get_user_model()


class TestDataFactory:
    """Factory for creating test data"""

    @staticmethod
    def create_teacher(username='teacher1', email='teacher@test.com', password='test123456'):
        """Create a test teacher user"""
        return User.objects.create_user(
            username=username,
            email=email,
            password=password,
            role='teacher',
            first_name='Test',
            last_name='Teacher'
        )

    @staticmethod
    def create_student(username='student1', email='student@test.com', password='test123456'):
        """Create a test student user"""
        return User.objects.create_user(
            username=username,
            email=email,
            password=password,
            role='student',
            first_name='Test',
            last_name='Student'
        )

    @staticmethod
    def create_quiz(teacher, title='Test Quiz', description='Test Description', is_published=False):
        """Create a test quiz"""
        return Quiz.objects.create(
            title=title,
            description=description,
            created_by=teacher,
            is_published=is_published
        )

    @staticmethod
    def create_question(quiz, text='What is 2+2?', difficulty_level=1, points=10):
        """Create a test question"""
        return Question.objects.create(
            quiz=quiz,
            text=text,
            difficulty_level=difficulty_level,
            points=points,
            order=1
        )

    @staticmethod
    def create_options(question, option_texts=['4', '5', '6', '7'], correct_index=0):
        """Create options for a question"""
        options = []
        for idx, text in enumerate(option_texts):
            option = Option.objects.create(
                question=question,
                text=text,
                is_correct=(idx == correct_index),
                order=idx + 1
            )
            options.append(option)
        return options

    @staticmethod
    def create_quiz_with_questions(teacher, num_questions=3):
        """Create a complete quiz with questions and options"""
        quiz = TestDataFactory.create_quiz(teacher, is_published=True)
        questions = []

        for i in range(num_questions):
            question = TestDataFactory.create_question(
                quiz,
                text=f'Question {i+1}?',
                difficulty_level=(i % 3) + 1,
                points=10
            )
            options = TestDataFactory.create_options(
                question,
                option_texts=[f'Option {j+1}' for j in range(4)],
                correct_index=0
            )
            questions.append(question)

        return quiz, questions

    @staticmethod
    def create_quiz_session(student, quiz):
        """Create a quiz session"""
        return StudentQuizSession.objects.create(
            student=student,
            quiz=quiz,
            status='in_progress',
            current_difficulty_level=1
        )

    @staticmethod
    def create_response(session, question, option, is_correct=True, time_spent=30, points_earned=10):
        """Create a quiz response"""
        return Response.objects.create(
            session=session,
            question=question,
            selected_option=option,
            is_correct=is_correct,
            time_spent_seconds=time_spent,
            points_earned=points_earned
        )

    @staticmethod
    def create_score(student, quiz, total_points=100, max_points=100, accuracy=100.0):
        """Create a quiz score"""
        return Score.objects.create(
            student=student,
            quiz=quiz,
            total_points=total_points,
            max_points=max_points,
            accuracy=accuracy
        )

    @staticmethod
    def create_difficulty_tracking(student, quiz, difficulty_level=1, success_rate=50.0):
        """Create difficulty tracking"""
        return DifficultyTracking.objects.create(
            student=student,
            quiz=quiz,
            current_difficulty_level=difficulty_level,
            success_rate_recent=success_rate,
            total_responses=10,
            correct_responses=5
        )

    @staticmethod
    def create_notification(recipient, notification_type='quiz_published', title='Test', quiz=None):
        """Create a notification"""
        return Notification.objects.create(
            recipient=recipient,
            notification_type=notification_type,
            title=title,
            message=f'Test message for {title}',
            quiz=quiz
        )
