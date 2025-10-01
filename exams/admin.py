from django.contrib import admin
from .models import UserProfile, Subject, QuestionPaper, Question, Answer, ExamSession, UserAnswer, StudyProgress


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'role', 'grade', 'school_name', 'created_at']
    list_filter = ['role', 'grade', 'created_at']
    search_fields = ['user__username', 'user__first_name', 'user__last_name', 'school_name']


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'created_at']
    search_fields = ['name', 'code']
    list_filter = ['created_at']


@admin.register(QuestionPaper)
class QuestionPaperAdmin(admin.ModelAdmin):
    list_display = ['title', 'subject', 'year', 'exam_type', 'exam_period', 'is_approved', 'is_scraped', 'total_marks']
    list_filter = ['subject', 'year', 'exam_type', 'exam_period', 'is_approved', 'is_scraped']
    search_fields = ['title', 'subject__name']
    readonly_fields = ['created_at', 'updated_at']
    actions = ['approve_papers', 'disapprove_papers']
    
    def approve_papers(self, request, queryset):
        queryset.update(is_approved=True)
        self.message_user(request, f'{queryset.count()} papers approved.')
    approve_papers.short_description = "Approve selected papers"
    
    def disapprove_papers(self, request, queryset):
        queryset.update(is_approved=False)
        self.message_user(request, f'{queryset.count()} papers disapproved.')
    disapprove_papers.short_description = "Disapprove selected papers"


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ['question_number', 'question_paper', 'question_type', 'difficulty', 'marks']
    list_filter = ['question_type', 'difficulty', 'question_paper__subject', 'question_paper__year']
    search_fields = ['question_text', 'question_number']
    raw_id_fields = ['question_paper']


@admin.register(Answer)
class AnswerAdmin(admin.ModelAdmin):
    list_display = ['question', 'is_correct', 'created_at']
    list_filter = ['is_correct', 'created_at']
    search_fields = ['answer_text', 'question__question_text']
    raw_id_fields = ['question']


@admin.register(ExamSession)
class ExamSessionAdmin(admin.ModelAdmin):
    list_display = ['user', 'question_paper', 'session_name', 'is_active', 'score_percentage', 'started_at']
    list_filter = ['is_active', 'started_at', 'question_paper__subject']
    search_fields = ['user__username', 'session_name', 'question_paper__title']
    readonly_fields = ['started_at', 'completed_at', 'score_percentage']


@admin.register(UserAnswer)
class UserAnswerAdmin(admin.ModelAdmin):
    list_display = ['exam_session', 'question', 'is_correct', 'marks_earned', 'answered_at']
    list_filter = ['is_correct', 'answered_at']
    search_fields = ['exam_session__user__username', 'question__question_text']
    raw_id_fields = ['exam_session', 'question', 'selected_answer']


@admin.register(StudyProgress)
class StudyProgressAdmin(admin.ModelAdmin):
    list_display = ['user', 'subject', 'questions_studied', 'accuracy_percentage', 'last_studied']
    list_filter = ['subject', 'last_studied']
    search_fields = ['user__username', 'subject__name']
    readonly_fields = ['accuracy_percentage']
