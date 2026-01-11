from collections import Counter

from django.db import transaction
from rest_framework import serializers

from exam.models import ExamAnswer, ExamSubmission
from question.models import Alternative
from student.models import Student


class ExamAnswerInputSerializer(serializers.Serializer):
    question_id = serializers.IntegerField()
    alternative_id = serializers.IntegerField()


class ExamSubmissionSerializer(serializers.ModelSerializer):
    submission_id = serializers.IntegerField(source='id', read_only=True)

    class Meta:
        model = ExamSubmission
        fields = ('submission_id', 'exam_id', 'student_id', 'submitted_at')


class ExamResultItemSerializer(serializers.Serializer):
    question_id = serializers.IntegerField()
    question_number = serializers.IntegerField()
    selected_alternative_id = serializers.IntegerField(allow_null=True)
    is_correct = serializers.BooleanField()


class ExamSubmissionResultSerializer(serializers.Serializer):
    submission_id = serializers.IntegerField()
    exam_id = serializers.IntegerField()
    student_id = serializers.IntegerField()
    total_questions = serializers.IntegerField()
    correct_count = serializers.IntegerField()
    accuracy_percent = serializers.FloatField()
    items = ExamResultItemSerializer(many=True)



class ExamSubmissionCreateSerializer(serializers.Serializer):
    student_id = serializers.IntegerField()
    answers = ExamAnswerInputSerializer(many=True)

    def validate(self, attrs):
        exam = self.context.get('exam')
        if exam is None:
            raise serializers.ValidationError('Exam context is required.')

        try:
            student = Student.objects.get(pk=attrs['student_id'])
        except Student.DoesNotExist:
            raise serializers.ValidationError({'student_id': 'Student not found.'})

        answers = attrs.get('answers') or []
        if not answers:
            raise serializers.ValidationError({'answers': 'Answers are required.'})

        question_ids = [answer['question_id'] for answer in answers]
        if len(set(question_ids)) != len(question_ids):
            duplicates = sorted(
                question_id
                for question_id, count in Counter(question_ids).items()
                if count > 1
            )
            raise serializers.ValidationError(
                {'answers': f'Duplicate question_id values: {duplicates}.'}
            )

        exam_question_ids = set(exam.questions.values_list('id', flat=True))
        payload_question_ids = set(question_ids)
        missing = exam_question_ids - payload_question_ids
        extra = payload_question_ids - exam_question_ids
        if missing or extra:
            detail = {}
            if missing:
                detail['missing_question_ids'] = sorted(missing)
            if extra:
                detail['extra_question_ids'] = sorted(extra)
            raise serializers.ValidationError({'answers': detail})

        alternative_ids = [answer['alternative_id'] for answer in answers]
        alternatives = Alternative.objects.filter(id__in=alternative_ids).values(
            'id', 'question_id', 'is_correct'
        )
        alternatives_by_id = {alt['id']: alt for alt in alternatives}
        if len(alternatives_by_id) != len(alternative_ids):
            invalid = sorted(set(alternative_ids) - set(alternatives_by_id.keys()))
            raise serializers.ValidationError(
                {'answers': {'invalid_alternative_ids': invalid}}
            )

        prepared = []
        for answer in answers:
            alternative = alternatives_by_id[answer['alternative_id']]
            question_id = answer['question_id']
            if alternative['question_id'] != question_id:
                raise serializers.ValidationError(
                    {
                        'answers': (
                            f'Alternative {alternative["id"]} does not belong '
                            f'to question {question_id}.'
                        )
                    }
                )
            prepared.append(
                {
                    'question_id': question_id,
                    'alternative_id': answer['alternative_id'],
                    'is_correct': bool(alternative['is_correct']),
                }
            )

        attrs['student'] = student
        attrs['prepared_answers'] = prepared
        return attrs

    def create(self, validated_data):
        exam = self.context['exam']
        student = validated_data['student']
        prepared_answers = validated_data['prepared_answers']

        with transaction.atomic():
            submission = ExamSubmission.objects.create(exam=exam, student=student)
            answers = [
                ExamAnswer(
                    submission=submission,
                    question_id=item['question_id'],
                    alternative_id=item['alternative_id'],
                    is_correct=item['is_correct'],
                )
                for item in prepared_answers
            ]
            ExamAnswer.objects.bulk_create(answers)
        return submission
