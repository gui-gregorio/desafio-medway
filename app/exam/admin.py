from django.contrib import admin

from exam.models import Exam, ExamAnswer, ExamQuestion, ExamSubmission


class ExamQuestionInline(admin.TabularInline):
    model = ExamQuestion


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    inlines = [ExamQuestionInline]


class ExamAnswerInline(admin.TabularInline):
    model = ExamAnswer
    readonly_fields = ('question', 'alternative', 'is_correct')
    extra = 0


@admin.register(ExamSubmission)
class ExamSubmissionAdmin(admin.ModelAdmin):
    list_display = ('id', 'exam', 'student', 'submitted_at')
    list_filter = ('exam', 'submitted_at')
    search_fields = ('student__email', 'student__name')
    readonly_fields = ('submitted_at',)
    inlines = [ExamAnswerInline]
