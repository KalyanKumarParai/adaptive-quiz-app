"""Django signals for triggering notifications and emails."""
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.core.mail import send_mail
from django.conf import settings
from .models import Quiz, Score, Notification


@receiver(pre_save, sender=Quiz)
def capture_quiz_publish_state(sender, instance, **kwargs):
    """Track publish state so notifications fire only on first publish."""
    if not instance.pk:
        instance._was_published = False
        return

    previous_instance = Quiz.objects.filter(pk=instance.pk).only('is_published').first()
    instance._was_published = previous_instance.is_published if previous_instance else False


@receiver(post_save, sender=Quiz)
def notify_quiz_published(sender, instance, created, **kwargs):
    """Send notification when quiz is published"""
    if created or not instance.is_published or getattr(instance, '_was_published', False):
        return

    # Quiz was just published (updated from unpublished to published)
    from django.contrib.auth import get_user_model
    User = get_user_model()
    students = User.objects.filter(role='student')

    for student in students:
        Notification.objects.create(
            recipient=student,
            notification_type='quiz_published',
            title=f'New Quiz Available: {instance.title}',
            message=f'Teacher {instance.created_by.first_name or instance.created_by.username} has published a new quiz: {instance.title}\n\n{instance.description}',
            quiz=instance
        )

        try:
            subject = f'New Quiz: {instance.title}'
            message = f"""
Hello {student.first_name or student.username},

A new quiz has been published: {instance.title}

Description: {instance.description}

Visit your dashboard to take the quiz!

Best regards,
Adaptive Quiz Platform
"""
            send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [student.email])
        except Exception as e:
            print(f"Error sending email to {student.email}: {str(e)}")


@receiver(post_save, sender=Score)
def notify_score_calculated(sender, instance, created, **kwargs):
    """Send notification when score is calculated"""
    if created:
        # Create notification for student
        Notification.objects.create(
            recipient=instance.student,
            notification_type='score_calculated',
            title=f'Quiz Results: {instance.quiz.title}',
            message=f'You scored {instance.total_points}/{instance.max_points} ({instance.accuracy:.1f}%) on {instance.quiz.title}',
            quiz=instance.quiz
        )

        # Send email to student
        try:
            subject = f'Your Quiz Results: {instance.quiz.title}'
            message = f"""
Hello {instance.student.first_name or instance.student.username},

Your quiz has been graded!

Quiz: {instance.quiz.title}
Your Score: {instance.total_points}/{instance.max_points}
Accuracy: {instance.accuracy:.1f}%

Visit your analytics dashboard to see detailed feedback.

Best regards,
Adaptive Quiz Platform
"""
            send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [instance.student.email])
        except Exception as e:
            print(f"Error sending email to {instance.student.email}: {str(e)}")

        # Create notification for teacher
        try:
            Notification.objects.create(
                recipient=instance.quiz.created_by,
                notification_type='student_completed',
                title=f'{instance.student.first_name or instance.student.username} Completed {instance.quiz.title}',
                message=f'{instance.student.first_name or instance.student.username} ({instance.student.email}) completed your quiz "{instance.quiz.title}" with a score of {instance.total_points}/{instance.max_points}.',
                quiz=instance.quiz
            )

            # Send email to teacher
            teacher = instance.quiz.created_by
            subject = f'Student Completed: {instance.quiz.title}'
            message = f"""
Hello {teacher.first_name or teacher.username},

A student has completed your quiz!

Student: {instance.student.first_name or instance.student.username} ({instance.student.email})
Quiz: {instance.quiz.title}
Score: {instance.total_points}/{instance.max_points}
Accuracy: {instance.accuracy:.1f}%

View student analytics in your teacher dashboard.

Best regards,
Adaptive Quiz Platform
"""
            send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [teacher.email])
        except Exception as e:
            print(f"Error sending teacher notification: {str(e)}")
