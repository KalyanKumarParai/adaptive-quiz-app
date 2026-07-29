from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (
    CustomUser, Quiz, Question, Option, StudentQuizSession,
    Response, Score, DifficultyTracking, Notification
)


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ['username', 'email', 'role', 'is_staff']
    list_filter = ['role', 'is_staff', 'date_joined']
    fieldsets = UserAdmin.fieldsets + (
        ('Role', {'fields': ('role',)}),
    )


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ['title', 'created_by', 'is_published', 'created_at']
    list_filter = ['is_published', 'created_at']
    search_fields = ['title', 'description']


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ['text', 'quiz', 'difficulty_level', 'points', 'order']
    list_filter = ['difficulty_level', 'quiz']
    search_fields = ['text', 'quiz__title']


@admin.register(Option)
class OptionAdmin(admin.ModelAdmin):
    list_display = ['text', 'question', 'is_correct']
    list_filter = ['is_correct']
    search_fields = ['text', 'question__text']


@admin.register(StudentQuizSession)
class StudentQuizSessionAdmin(admin.ModelAdmin):
    list_display = ['student', 'quiz', 'status', 'current_difficulty_level', 'started_at']
    list_filter = ['status', 'current_difficulty_level', 'started_at']
    search_fields = ['student__username', 'quiz__title']


@admin.register(Response)
class ResponseAdmin(admin.ModelAdmin):
    list_display = ['session', 'question', 'is_correct', 'points_earned', 'answered_at']
    list_filter = ['is_correct', 'answered_at']
    search_fields = ['session__student__username', 'question__text']


@admin.register(Score)
class ScoreAdmin(admin.ModelAdmin):
    list_display = ['student', 'quiz', 'total_points', 'max_points', 'accuracy', 'completed_at']
    list_filter = ['completed_at', 'quiz']
    search_fields = ['student__username', 'quiz__title']


@admin.register(DifficultyTracking)
class DifficultyTrackingAdmin(admin.ModelAdmin):
    list_display = ['student', 'quiz', 'current_difficulty_level', 'success_rate_recent', 'total_responses']
    list_filter = ['current_difficulty_level', 'updated_at']
    search_fields = ['student__username', 'quiz__title']


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['recipient', 'notification_type', 'title', 'is_read', 'created_at']
    list_filter = ['notification_type', 'is_read', 'created_at']
    search_fields = ['recipient__username', 'title', 'message']
    readonly_fields = ['created_at']
