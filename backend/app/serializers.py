from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.contrib.auth import get_user_model
from .models import (
    Quiz, Question, Option, StudentQuizSession, Response, Score, DifficultyTracking, Notification
)

User = get_user_model()


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Custom JWT serializer that includes user info in token claims"""
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['username'] = user.username
        token['role'] = user.role
        token['email'] = user.email
        return token


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for user registration"""
    password = serializers.CharField(write_only=True, min_length=6)
    password_confirm = serializers.CharField(write_only=True, min_length=6)
    role = serializers.CharField(default='student', required=False)
    first_name = serializers.CharField(required=False, allow_blank=True)
    last_name = serializers.CharField(required=False, allow_blank=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'password_confirm', 'role', 'first_name', 'last_name']

    def validate(self, data):
        if data['password'] != data.pop('password_confirm'):
            raise serializers.ValidationError("Passwords do not match")

        # Validate role
        role = data.get('role', 'student')
        if role not in ['student', 'teacher']:
            raise serializers.ValidationError("Role must be 'student' or 'teacher'")

        return data

    def create(self, validated_data):
        # Extract role before passing to create_user
        role = validated_data.pop('role', 'student')

        # Create user
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', '')
        )

        # Set role
        user.role = role
        user.save()

        return user


class UserSerializer(serializers.ModelSerializer):
    """Serializer for user information"""
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'role']
        read_only_fields = ['id']


class OptionSerializer(serializers.ModelSerializer):
    """Serializer for quiz options/answers"""
    class Meta:
        model = Option
        fields = ['id', 'text', 'is_correct', 'order']

    def to_representation(self, instance):
        """Hide correct answer from students"""
        data = super().to_representation(instance)
        request = self.context.get('request')
        if request and request.method == 'GET':
            user = getattr(request, 'user', None)
            if not user or not user.is_authenticated or getattr(user, 'role', None) == 'student':
                data.pop('is_correct', None)
        return data


class QuestionSerializer(serializers.ModelSerializer):
    """Serializer for quiz questions"""
    options = OptionSerializer(many=True, required=False)

    class Meta:
        model = Question
        fields = ['id', 'quiz', 'text', 'difficulty_level', 'points', 'order', 'options']
        read_only_fields = ['id']

    def validate_options(self, options):
        if not options:
            return options
        populated_options = [option for option in options if option.get('text', '').strip()]
        if len(populated_options) < 2:
            raise serializers.ValidationError("At least two options are required")
        if not any(option.get('is_correct') for option in populated_options):
            raise serializers.ValidationError("At least one option must be marked as correct")
        return populated_options

    def create(self, validated_data):
        options_data = validated_data.pop('options', [])
        question = Question.objects.create(**validated_data)
        self._replace_options(question, options_data)
        return question

    def update(self, instance, validated_data):
        options_data = validated_data.pop('options', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if options_data is not None:
            self._replace_options(instance, options_data)

        return instance

    def _replace_options(self, question, options_data):
        if options_data is None:
            return

        question.options.all().delete()
        for index, option_data in enumerate(options_data, start=1):
            text = option_data.get('text', '').strip()
            if not text:
                continue
            Option.objects.create(
                question=question,
                text=text,
                is_correct=bool(option_data.get('is_correct', False)),
                order=option_data.get('order', index),
            )


class QuizSerializer(serializers.ModelSerializer):
    """Serializer for quizzes"""
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    question_count = serializers.SerializerMethodField()

    class Meta:
        model = Quiz
        fields = ['id', 'title', 'description', 'created_by', 'created_by_username',
                  'created_at', 'updated_at', 'is_published', 'question_count']
        read_only_fields = ['id', 'created_at', 'updated_at', 'created_by_username', 'created_by']

    def get_question_count(self, obj):
        return obj.questions.count()


class QuizDetailSerializer(QuizSerializer):
    """Detailed quiz serializer with questions"""
    questions = QuestionSerializer(many=True, read_only=True)

    class Meta(QuizSerializer.Meta):
        fields = QuizSerializer.Meta.fields + ['questions']


class ResponseSerializer(serializers.ModelSerializer):
    """Serializer for question responses"""
    question_text = serializers.CharField(source='question.text', read_only=True)

    class Meta:
        model = Response
        fields = ['id', 'question', 'question_text', 'selected_option', 'is_correct',
                  'time_spent_seconds', 'points_earned', 'answered_at']
        read_only_fields = ['id', 'is_correct', 'points_earned', 'answered_at']


class StudentQuizSessionDetailSerializer(serializers.ModelSerializer):
    """Serializer for student quiz sessions"""
    quiz_title = serializers.CharField(source='quiz.title', read_only=True)
    student_username = serializers.CharField(source='student.username', read_only=True)
    responses = ResponseSerializer(many=True, read_only=True)

    class Meta:
        model = StudentQuizSession
        fields = ['id', 'student', 'student_username', 'quiz', 'quiz_title', 'status',
                  'current_difficulty_level', 'started_at', 'updated_at', 'completed_at', 'responses']
        read_only_fields = ['id', 'started_at', 'updated_at', 'completed_at']


class StudentQuizSessionSerializer(serializers.ModelSerializer):
    """Serializer for student quiz sessions (list view)"""
    quiz_title = serializers.CharField(source='quiz.title', read_only=True)
    student_username = serializers.CharField(source='student.username', read_only=True)

    class Meta:
        model = StudentQuizSession
        fields = ['id', 'student', 'student_username', 'quiz', 'quiz_title', 'status',
                  'current_difficulty_level', 'started_at', 'updated_at', 'completed_at']


class ScoreSerializer(serializers.ModelSerializer):
    """Serializer for quiz scores"""
    student_username = serializers.CharField(source='student.username', read_only=True)
    quiz_title = serializers.CharField(source='quiz.title', read_only=True)

    class Meta:
        model = Score
        fields = ['id', 'student', 'student_username', 'quiz', 'quiz_title',
                  'total_points', 'max_points', 'accuracy', 'completed_at']
        read_only_fields = ['id', 'completed_at']


class DifficultyTrackingSerializer(serializers.ModelSerializer):
    """Serializer for difficulty tracking"""
    student_username = serializers.CharField(source='student.username', read_only=True)
    quiz_title = serializers.CharField(source='quiz.title', read_only=True)

    class Meta:
        model = DifficultyTracking
        fields = ['id', 'student', 'student_username', 'quiz', 'quiz_title',
                  'current_difficulty_level', 'success_rate_recent', 'avg_time_spent',
                  'total_responses', 'correct_responses', 'updated_at']
        read_only_fields = ['id', 'updated_at']


class NotificationSerializer(serializers.ModelSerializer):
    """Serializer for notifications"""
    recipient_username = serializers.CharField(source='recipient.username', read_only=True)
    quiz_title = serializers.CharField(source='quiz.title', read_only=True, allow_null=True)

    class Meta:
        model = Notification
        fields = ['id', 'recipient', 'recipient_username', 'notification_type', 'title',
                  'message', 'quiz', 'quiz_title', 'is_read', 'created_at']
        read_only_fields = ['id', 'created_at']
