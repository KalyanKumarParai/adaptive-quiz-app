import ast
import re
import traceback

from django.contrib.auth import get_user_model
from django.core.exceptions import ObjectDoesNotExist
from django.db.models import Avg, Count
from rest_framework import permissions, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response as DRFResponse
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from .difficulty_adapter import DifficultyAdapter
from .models import (
    DifficultyTracking,
    Notification,
    Option,
    Question,
    Quiz,
    Response,
    Score,
    StudentQuizSession,
)
from .serializers import (
    CustomTokenObtainPairSerializer,
    DifficultyTrackingSerializer,
    NotificationSerializer,
    QuestionSerializer,
    QuizDetailSerializer,
    QuizSerializer,
    ResponseSerializer,
    ScoreSerializer,
    StudentQuizSessionDetailSerializer,
    StudentQuizSessionSerializer,
    UserSerializer,
)

User = get_user_model()
QUIZ_QUESTION_LIMIT = 20


class CustomTokenObtainPairView(TokenObtainPairView):
    """Custom JWT token view with user info."""

    serializer_class = CustomTokenObtainPairSerializer


class RegisterView(APIView):
    """User registration endpoint."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        try:
            username = request.data.get('username')
            email = request.data.get('email')
            password = request.data.get('password')
            password_confirm = request.data.get('password_confirm')
            role = request.data.get('role', 'student')

            if not username or not email or not password or not password_confirm:
                return DRFResponse(
                    {'error': 'Username, email, and password are required'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if password != password_confirm:
                return DRFResponse(
                    {'error': 'Passwords do not match'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if role not in ['student', 'teacher']:
                return DRFResponse(
                    {'error': 'Role must be student or teacher'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if User.objects.filter(username=username).exists():
                return DRFResponse(
                    {'error': 'Username already exists'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=request.data.get('first_name', ''),
                last_name=request.data.get('last_name', ''),
                role=role,
            )

            return DRFResponse(
                {
                    'message': 'User registered successfully',
                    'user': UserSerializer(user).data,
                },
                status=status.HTTP_201_CREATED,
            )
        except Exception as exc:
            error_msg = traceback.format_exc()
            print(f"Registration Error: {error_msg}")
            return DRFResponse(
                {'error': f'Registration failed: {str(exc)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class UserViewSet(viewsets.ModelViewSet):
    """ViewSet for user management."""

    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=False, methods=['get', 'patch'])
    def me(self, request):
        if request.method == 'GET':
            serializer = self.get_serializer(request.user)
            return DRFResponse(serializer.data)

        serializer = self.get_serializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return DRFResponse(serializer.data)

    def get_permissions(self):
        if self.action == 'create':
            return [permissions.AllowAny()]
        if self.action == 'list':
            return [permissions.IsAdminUser()]
        return super().get_permissions()


class QuizViewSet(viewsets.ModelViewSet):
    """ViewSet for quiz management."""

    queryset = Quiz.objects.select_related('created_by').all()
    serializer_class = QuizSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return QuizDetailSerializer
        return QuizSerializer

    def get_queryset(self):
        user = self.request.user
        queryset = Quiz.objects.select_related('created_by').prefetch_related('questions__options')
        if not user or not user.is_authenticated:
            return queryset.filter(is_published=True)
        if user.role == 'teacher':
            return queryset.filter(created_by=user)
        return queryset.filter(is_published=True)

    def get_permissions(self):
        if self.action in ['list', 'retrieve', 'questions']:
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated()]

    def perform_create(self, serializer):
        if self.request.user.role != 'teacher':
            raise PermissionDenied("Only teachers can create quizzes")
        serializer.save(created_by=self.request.user)

    def perform_update(self, serializer):
        if self.request.user != serializer.instance.created_by and not self.request.user.is_staff:
            raise PermissionDenied("You can only edit your own quizzes")
        serializer.save()

    def perform_destroy(self, instance):
        if self.request.user != instance.created_by and not self.request.user.is_staff:
            raise PermissionDenied("You can only delete your own quizzes")
        instance.delete()

    @action(detail=True, methods=['get'])
    def questions(self, request, pk=None):
        quiz = self.get_object()
        serializer = QuestionSerializer(quiz.questions.all(), many=True, context={'request': request})
        return DRFResponse(serializer.data)

    @action(detail=True, methods=['post'])
    def start(self, request, pk=None):
        if request.user.role != 'student':
            raise PermissionDenied("Only students can start quizzes")

        quiz = self.get_object()
        existing_session = StudentQuizSession.objects.filter(
            student=request.user,
            quiz=quiz,
            status='in_progress',
        ).first()

        if existing_session and existing_session.responses.exists():
            return DRFResponse(
                {'error': 'You already have a quiz in progress. Complete it first.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if existing_session and not existing_session.responses.exists():
            existing_session.status = 'abandoned'
            existing_session.save(update_fields=['status', 'updated_at'])

        session, created = StudentQuizSession.objects.get_or_create(
            student=request.user,
            quiz=quiz,
            defaults={'status': 'in_progress', 'current_difficulty_level': 1},
        )

        if not created:
            session.status = 'in_progress'
            session.current_difficulty_level = 1
            session.responses.all().delete()
            Score.objects.filter(student=request.user, quiz=quiz).delete()
            session.save()

        serializer = StudentQuizSessionDetailSerializer(session)
        return DRFResponse(serializer.data)

    @action(detail=True, methods=['post'])
    def submit_response(self, request, pk=None):
        if request.user.role != 'student':
            raise PermissionDenied("Only students can submit responses")

        quiz = self.get_object()
        session = StudentQuizSession.objects.filter(
            student=request.user,
            quiz=quiz,
            status='in_progress',
        ).first()

        if not session:
            return DRFResponse(
                {'error': 'No active quiz session'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if session.responses.count() >= QUIZ_QUESTION_LIMIT:
            return DRFResponse(
                {'error': f'This quiz session is limited to {QUIZ_QUESTION_LIMIT} questions.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        question_id = request.data.get('question_id')
        option_id = request.data.get('option_id')
        time_spent = int(request.data.get('time_spent_seconds', 0) or 0)

        try:
            question = Question.objects.get(id=question_id, quiz=quiz)
            option = Option.objects.get(id=option_id, question=question)
        except ObjectDoesNotExist:
            return DRFResponse(
                {'error': 'Invalid question or option'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if Response.objects.filter(session=session, question=question).exists():
            return DRFResponse(
                {'error': 'You have already answered this question'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        is_correct = option.is_correct
        response = Response.objects.create(
            session=session,
            question=question,
            selected_option=option,
            is_correct=is_correct,
            time_spent_seconds=time_spent,
            points_earned=question.points if is_correct else 0,
        )

        DifficultyAdapter.update_tracking(request.user, quiz, question, is_correct, time_spent)
        serializer = ResponseSerializer(response)
        return DRFResponse(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        if request.user.role != 'student':
            raise PermissionDenied("Only students can complete quizzes")

        quiz = self.get_object()
        session = StudentQuizSession.objects.filter(
            student=request.user,
            quiz=quiz,
            status='in_progress',
        ).first()

        if not session:
            return DRFResponse(
                {'error': 'No active quiz session'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        responses = session.responses.select_related('question').all()
        total_points = sum(response.points_earned for response in responses)
        max_points = sum(response.question.points for response in responses)
        accuracy = (total_points / max_points * 100) if max_points > 0 else 0

        score = Score.objects.create(
            student=request.user,
            quiz=quiz,
            total_points=total_points,
            max_points=max_points,
            accuracy=accuracy,
        )

        session.status = 'completed'
        session.completed_at = responses.last().answered_at if responses else None
        session.save(update_fields=['status', 'completed_at', 'updated_at'])

        return DRFResponse(
            {
                'message': 'Quiz completed successfully',
                'score': ScoreSerializer(score).data,
            }
        )

    @action(detail=True, methods=['post'])
    def next_question(self, request, pk=None):
        if request.user.role != 'student':
            raise PermissionDenied("Only students can request questions")

        quiz = self.get_object()
        session = StudentQuizSession.objects.filter(
            student=request.user,
            quiz=quiz,
            status='in_progress',
        ).first()

        if not session:
            return DRFResponse(
                {'error': 'No active quiz session'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        answered_count = session.responses.count()
        if answered_count >= QUIZ_QUESTION_LIMIT:
            return DRFResponse(
                {
                    'error': 'Question limit reached for this adaptive session.',
                    'message': f'This quiz serves {QUIZ_QUESTION_LIMIT} questions per attempt.',
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        answered_ids = session.responses.values_list('question_id', flat=True)
        difficulty = DifficultyAdapter.get_next_difficulty(request.user, quiz)
        session.current_difficulty_level = difficulty
        session.save(update_fields=['current_difficulty_level', 'updated_at'])

        question = (
            Question.objects.filter(quiz=quiz, difficulty_level=difficulty)
            .annotate(option_total=Count('options'))
            .filter(option_total__gte=2)
            .exclude(id__in=answered_ids)
            .prefetch_related('options')
            .first()
        )

        if not question:
            question = (
                Question.objects.filter(quiz=quiz)
                .annotate(option_total=Count('options'))
                .filter(option_total__gte=2)
                .exclude(id__in=answered_ids)
                .prefetch_related('options')
                .order_by('difficulty_level', 'order', 'id')
                .first()
            )

        if not question:
            return DRFResponse(
                {
                    'error': 'No answerable questions are available for this quiz.',
                    'message': 'This quiz needs at least one question with two or more options.',
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = QuestionSerializer(question, context={'request': request})
        return DRFResponse(serializer.data)


class QuestionViewSet(viewsets.ModelViewSet):
    """ViewSet for question management."""

    queryset = Question.objects.select_related('quiz').prefetch_related('options').all()
    serializer_class = QuestionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        quiz_id = self.request.query_params.get('quiz_id')
        queryset = Question.objects.select_related('quiz').prefetch_related('options')
        user = self.request.user

        if user and user.is_authenticated and getattr(user, 'role', None) == 'teacher' and not user.is_staff:
            queryset = queryset.filter(quiz__created_by=user)

        if quiz_id:
            queryset = queryset.filter(quiz_id=quiz_id)

        return queryset

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated()]

    def perform_create(self, serializer):
        if self.request.user.role != 'teacher':
            raise PermissionDenied("Only teachers can add questions")

        quiz = serializer.validated_data.get('quiz')
        if not quiz:
            raise serializers.ValidationError("Quiz field is required")
        if quiz.created_by != self.request.user and not self.request.user.is_staff:
            raise PermissionDenied("You can only add questions to your own quizzes")

        serializer.save()

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        options_data = self._extract_options_payload(request.data)
        valid_options = [
            option_data
            for option_data in options_data
            if isinstance(option_data, dict) and str(option_data.get('text', '')).strip()
        ]

        if len(valid_options) < 2:
            raise serializers.ValidationError({'options': ['Add at least two answer options.']})
        if not any(bool(option_data.get('is_correct', False)) for option_data in valid_options):
            raise serializers.ValidationError({'options': ['Mark at least one option as correct.']})

        self.perform_create(serializer)

        question = serializer.instance
        question.options.all().delete()
        for index, option_data in enumerate(valid_options, start=1):
            Option.objects.create(
                question=question,
                text=str(option_data.get('text', '')).strip(),
                is_correct=bool(option_data.get('is_correct', False)),
                order=index,
            )

        output = self.get_serializer(question, context=self.get_serializer_context())
        headers = self.get_success_headers(output.data)
        return DRFResponse(output.data, status=status.HTTP_201_CREATED, headers=headers)

    def _extract_options_payload(self, payload):
        if hasattr(payload, 'getlist'):
            raw_options = payload.getlist('options')
            if raw_options:
                parsed_options = []
                for option in raw_options:
                    if isinstance(option, dict):
                        parsed_options.append(option)
                        continue
                    if isinstance(option, str) and option.strip():
                        try:
                            parsed_option = ast.literal_eval(option)
                            if isinstance(parsed_option, dict):
                                parsed_options.append(parsed_option)
                        except (ValueError, SyntaxError):
                            continue
                if parsed_options:
                    return parsed_options

        direct_options = payload.get('options', [])
        if isinstance(direct_options, list):
            return direct_options
        if isinstance(direct_options, str) and direct_options.strip():
            try:
                parsed = ast.literal_eval(direct_options)
                if isinstance(parsed, list):
                    return parsed
            except (ValueError, SyntaxError):
                pass

        indexed_options = {}
        for key, value in payload.items():
            match = re.match(r'^options\[(\d+)\]\[(\w+)\]$', str(key))
            if not match:
                continue
            index = int(match.group(1))
            field = match.group(2)
            indexed_options.setdefault(index, {})[field] = value

        if indexed_options:
            return [indexed_options[index] for index in sorted(indexed_options.keys())]

        return []

    def perform_update(self, serializer):
        if self.request.user.role != 'teacher':
            raise PermissionDenied("Only teachers can edit questions")
        if serializer.instance.quiz.created_by != self.request.user and not self.request.user.is_staff:
            raise PermissionDenied("You can only edit questions on your own quizzes")
        serializer.save()

    def perform_destroy(self, instance):
        if self.request.user.role != 'teacher':
            raise PermissionDenied("Only teachers can delete questions")
        if instance.quiz.created_by != self.request.user and not self.request.user.is_staff:
            raise PermissionDenied("You can only delete questions on your own quizzes")
        instance.delete()


class StudentQuizSessionViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for viewing student quiz sessions."""

    serializer_class = StudentQuizSessionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role == 'teacher':
            return StudentQuizSession.objects.filter(quiz__created_by=user).select_related('student', 'quiz')
        return StudentQuizSession.objects.filter(student=user).select_related('student', 'quiz')

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return StudentQuizSessionDetailSerializer
        return StudentQuizSessionSerializer


class ScoreViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for viewing quiz scores."""

    serializer_class = ScoreSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = Score.objects.select_related('student', 'quiz').order_by('-completed_at')
        if user.role == 'teacher':
            return queryset.filter(quiz__created_by=user)
        return queryset.filter(student=user)

    @action(detail=False, methods=['get'])
    def summary(self, request):
        queryset = self.get_queryset()
        total_points = sum(score.total_points for score in queryset)
        max_points = sum(score.max_points for score in queryset)
        average_accuracy = queryset.aggregate(avg=Avg('accuracy'))['avg'] or 0
        return DRFResponse(
            {
                'total_quizzes': queryset.count(),
                'total_points': total_points,
                'max_points': max_points,
                'average_accuracy': round(average_accuracy, 2),
                'overall_accuracy': round((total_points / max_points * 100) if max_points else 0, 2),
            }
        )

    @action(detail=False, methods=['get'])
    def teacher_dashboard(self, request):
        if request.user.role != 'teacher':
            raise PermissionDenied("Only teachers can access teacher analytics")

        quizzes = Quiz.objects.filter(created_by=request.user).annotate(
            question_total=Count('questions', distinct=True),
            session_total=Count('sessions', distinct=True),
        )
        score_queryset = Score.objects.filter(quiz__created_by=request.user).select_related('student', 'quiz')

        return DRFResponse(
            {
                'total_quizzes': quizzes.count(),
                'published_quizzes': quizzes.filter(is_published=True).count(),
                'total_questions': sum(quiz.question_total for quiz in quizzes),
                'total_attempts': score_queryset.count(),
                'average_accuracy': round(score_queryset.aggregate(avg=Avg('accuracy'))['avg'] or 0, 2),
                'recent_scores': ScoreSerializer(score_queryset[:10], many=True).data,
            }
        )


class DifficultyTrackingViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for viewing difficulty tracking."""

    serializer_class = DifficultyTrackingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = DifficultyTracking.objects.select_related('student', 'quiz').order_by('-updated_at')
        if user.role == 'teacher':
            return queryset.filter(quiz__created_by=user)
        return queryset.filter(student=user)


class NotificationViewSet(viewsets.ModelViewSet):
    """ViewSet for managing notifications."""

    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(recipient=self.request.user).select_related('quiz')

    def create(self, request, *args, **kwargs):
        return DRFResponse(
            {'detail': 'Notifications are created automatically by the system'},
            status=status.HTTP_403_FORBIDDEN,
        )

    @action(detail=True, methods=['post'])
    def mark_as_read(self, request, pk=None):
        notification = self.get_object()
        notification.is_read = True
        notification.save(update_fields=['is_read'])
        return DRFResponse({'status': 'notification marked as read'})

    @action(detail=False, methods=['post'])
    def mark_all_read(self, request):
        Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
        return DRFResponse({'status': 'all notifications marked as read'})

    @action(detail=False, methods=['get'])
    def unread_count(self, request):
        count = Notification.objects.filter(recipient=request.user, is_read=False).count()
        return DRFResponse({'unread_count': count})
