from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator


class CustomUser(AbstractUser):
    """Extended User model with role-based access"""
    ROLE_CHOICES = [
        ('student', 'Student'),
        ('teacher', 'Teacher'),
    ]
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='student')

    class Meta:
        db_table = 'auth_user'

    def __str__(self):
        return f"{self.username} ({self.role})"


class Quiz(models.Model):
    """Quiz model for storing quiz information"""
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    created_by = models.ForeignKey(CustomUser, on_delete=models.CASCADE, limit_choices_to={'role': 'teacher'})
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_published = models.BooleanField(default=False)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class Question(models.Model):
    """Question model with difficulty levels"""
    DIFFICULTY_CHOICES = [
        (1, 'Easy'),
        (2, 'Medium'),
        (3, 'Hard'),
    ]

    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='questions')
    text = models.TextField()
    difficulty_level = models.IntegerField(choices=DIFFICULTY_CHOICES, default=1)
    points = models.IntegerField(default=1, validators=[MinValueValidator(0)])
    order = models.IntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.quiz.title} - Q{self.order} (Level {self.difficulty_level})"


class Option(models.Model):
    """Answer options for questions"""
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='options')
    text = models.TextField()
    is_correct = models.BooleanField(default=False)
    order = models.IntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.question.text[:50]} - {self.text[:50]}"


class StudentQuizSession(models.Model):
    """Track student participation in quizzes"""
    STATUS_CHOICES = [
        ('started', 'Started'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('abandoned', 'Abandoned'),
    ]

    student = models.ForeignKey(CustomUser, on_delete=models.CASCADE, limit_choices_to={'role': 'student'})
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='sessions')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='started')
    current_difficulty_level = models.IntegerField(default=1, choices=[(1, 'Easy'), (2, 'Medium'), (3, 'Hard')])
    started_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        unique_together = ('student', 'quiz')
        ordering = ['-started_at']

    def __str__(self):
        return f"{self.student.username} - {self.quiz.title}"


class Response(models.Model):
    """Track individual question responses"""
    session = models.ForeignKey(StudentQuizSession, on_delete=models.CASCADE, related_name='responses')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_option = models.ForeignKey(Option, on_delete=models.SET_NULL, null=True, blank=True)
    is_correct = models.BooleanField(default=False)
    time_spent_seconds = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    points_earned = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    answered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['answered_at']

    def __str__(self):
        return f"{self.session.student.username} - Q: {self.question.text[:50]}"


class Score(models.Model):
    """Summary scores for completed quizzes"""
    student = models.ForeignKey(CustomUser, on_delete=models.CASCADE, limit_choices_to={'role': 'student'})
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE)
    total_points = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    max_points = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    accuracy = models.FloatField(default=0.0, validators=[MinValueValidator(0), MaxValueValidator(100)])
    completed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('student', 'quiz', 'completed_at')
        ordering = ['-completed_at']

    def __str__(self):
        return f"{self.student.username} - {self.quiz.title}: {self.total_points}/{self.max_points}"


class Notification(models.Model):
    """Notification system for users"""
    NOTIFICATION_TYPE_CHOICES = [
        ('quiz_published', 'Quiz Published'),
        ('quiz_submitted', 'Quiz Submitted'),
        ('score_calculated', 'Score Calculated'),
        ('student_completed', 'Student Completed Quiz'),
    ]

    recipient = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=50, choices=NOTIFICATION_TYPE_CHOICES)
    title = models.CharField(max_length=255)
    message = models.TextField()
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, null=True, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.recipient.username} - {self.title}"


class DifficultyTracking(models.Model):
    """Track performance metrics for difficulty adaptation"""
    student = models.ForeignKey(CustomUser, on_delete=models.CASCADE, limit_choices_to={'role': 'student'})
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE)
    current_difficulty_level = models.IntegerField(default=1, choices=[(1, 'Easy'), (2, 'Medium'), (3, 'Hard')])
    success_rate_recent = models.FloatField(default=0.0, validators=[MinValueValidator(0), MaxValueValidator(100)])
    avg_time_spent = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    total_responses = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    correct_responses = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('student', 'quiz')
        ordering = ['-updated_at']

    def __str__(self):
        return f"{self.student.username} - {self.quiz.title} (Level {self.current_difficulty_level})"
