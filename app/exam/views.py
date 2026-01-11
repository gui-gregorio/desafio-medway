from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from exam.models import Exam, ExamQuestion, ExamSubmission
from exam.serializers import (
    ExamSubmissionCreateSerializer,
    ExamSubmissionResultSerializer,
    ExamSubmissionSerializer,
)


class ExamSubmissionCreateView(APIView):
    def post(self, request, exam_id):
        exam = get_object_or_404(Exam, pk=exam_id)
        serializer = ExamSubmissionCreateSerializer(
            data=request.data,
            context={'exam': exam},
        )
        serializer.is_valid(raise_exception=True)
        submission = serializer.save()
        response_serializer = ExamSubmissionSerializer(submission)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)


class ExamSubmissionResultsView(APIView):
    def get(self, request, exam_id, submission_id):
        submission = get_object_or_404(
            ExamSubmission,
            pk=submission_id,
            exam_id=exam_id,
        )
        answers = submission.answers.select_related('question', 'alternative')
        answers_by_question_id = {answer.question_id: answer for answer in answers}
        exam_questions = ExamQuestion.objects.filter(exam=submission.exam).order_by('number')

        items = []
        for exam_question in exam_questions:
            answer = answers_by_question_id.get(exam_question.question_id)
            items.append(
                {
                    'question_id': exam_question.question_id,
                    'question_number': exam_question.number,
                    'selected_alternative_id': (
                        answer.alternative_id if answer else None
                    ),
                    'is_correct': bool(answer.is_correct) if answer else False,
                }
            )

        total_questions = submission.exam.questions.count()
        correct_count = sum(1 for answer in answers if answer.is_correct)
        accuracy_percent = (
            (correct_count / total_questions) * 100 if total_questions else 0.0
        )

        data = {
            'submission_id': submission.id,
            'exam_id': submission.exam_id,
            'student_id': submission.student_id,
            'total_questions': total_questions,
            'correct_count': correct_count,
            'accuracy_percent': round(accuracy_percent, 2),
            'items': items,
        }

        result_serializer = ExamSubmissionResultSerializer(data=data)
        result_serializer.is_valid(raise_exception=True)
        return Response(result_serializer.data, status=status.HTTP_200_OK)
