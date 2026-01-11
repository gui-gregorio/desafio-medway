from django.urls import path

from exam import views

urlpatterns = [
    path(
        'exams/<int:exam_id>/submissions/',
        views.ExamSubmissionCreateView.as_view(),
        name='exam-submission-create',
    ),
    path(
        'exams/<int:exam_id>/submissions/<int:submission_id>/results/',
        views.ExamSubmissionResultsView.as_view(),
        name='exam-submission-results',
    ),
]
