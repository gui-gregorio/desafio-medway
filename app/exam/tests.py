from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from exam.models import Exam, ExamAnswer, ExamQuestion, ExamSubmission
from question.models import Alternative, Question
from student.models import Student


class ExamSubmissionCreateViewTests(APITestCase):
    def setUp(self):
        self.student = Student.objects.create_user(
            username='student1',
            email='student@test.com',
            password='testpass123',
            name='Test Student',
        )
        self.exam = Exam.objects.create(name='Test Exam')

        self.question1 = Question.objects.create(content='What is 2+2?')
        self.alt1_correct = Alternative.objects.create(
            question=self.question1, content='4', option=1, is_correct=True
        )
        self.alt1_wrong = Alternative.objects.create(
            question=self.question1, content='5', option=2, is_correct=False
        )

        self.question2 = Question.objects.create(content='What is 3+3?')
        self.alt2_correct = Alternative.objects.create(
            question=self.question2, content='6', option=1, is_correct=True
        )
        self.alt2_wrong = Alternative.objects.create(
            question=self.question2, content='7', option=2, is_correct=False
        )

        ExamQuestion.objects.create(exam=self.exam, question=self.question1, number=1)
        ExamQuestion.objects.create(exam=self.exam, question=self.question2, number=2)

        self.url = reverse('exam-submission-create', kwargs={'exam_id': self.exam.id})

    def test_submit_exam_successfully(self):
        data = {
            'student_id': self.student.id,
            'answers': [
                {'question_id': self.question1.id, 'alternative_id': self.alt1_correct.id},
                {'question_id': self.question2.id, 'alternative_id': self.alt2_correct.id},
            ],
        }
        response = self.client.post(self.url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('submission_id', response.data)
        self.assertEqual(response.data['exam_id'], self.exam.id)
        self.assertEqual(response.data['student_id'], self.student.id)

        submission = ExamSubmission.objects.get(id=response.data['submission_id'])
        self.assertEqual(submission.answers.count(), 2)

    def test_submit_exam_with_wrong_answers(self):
        data = {
            'student_id': self.student.id,
            'answers': [
                {'question_id': self.question1.id, 'alternative_id': self.alt1_wrong.id},
                {'question_id': self.question2.id, 'alternative_id': self.alt2_wrong.id},
            ],
        }
        response = self.client.post(self.url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        submission = ExamSubmission.objects.get(id=response.data['submission_id'])
        correct_answers = submission.answers.filter(is_correct=True).count()
        self.assertEqual(correct_answers, 0)

    def test_submit_exam_missing_questions(self):
        data = {
            'student_id': self.student.id,
            'answers': [
                {'question_id': self.question1.id, 'alternative_id': self.alt1_correct.id},
            ],
        }
        response = self.client.post(self.url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('answers', response.data)

    def test_submit_exam_duplicate_questions(self):
        data = {
            'student_id': self.student.id,
            'answers': [
                {'question_id': self.question1.id, 'alternative_id': self.alt1_correct.id},
                {'question_id': self.question1.id, 'alternative_id': self.alt1_wrong.id},
            ],
        }
        response = self.client.post(self.url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_submit_exam_invalid_student(self):
        data = {
            'student_id': 99999,
            'answers': [
                {'question_id': self.question1.id, 'alternative_id': self.alt1_correct.id},
                {'question_id': self.question2.id, 'alternative_id': self.alt2_correct.id},
            ],
        }
        response = self.client.post(self.url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('student_id', response.data)

    def test_submit_exam_alternative_wrong_question(self):
        data = {
            'student_id': self.student.id,
            'answers': [
                {'question_id': self.question1.id, 'alternative_id': self.alt2_correct.id},
                {'question_id': self.question2.id, 'alternative_id': self.alt2_correct.id},
            ],
        }
        response = self.client.post(self.url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_submit_exam_nonexistent_exam(self):
        url = reverse('exam-submission-create', kwargs={'exam_id': 99999})
        data = {
            'student_id': self.student.id,
            'answers': [],
        }
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class ExamSubmissionResultsViewTests(APITestCase):
    def setUp(self):
        self.student = Student.objects.create_user(
            username='student1',
            email='student@test.com',
            password='testpass123',
            name='Test Student',
        )
        self.exam = Exam.objects.create(name='Test Exam')

        self.question1 = Question.objects.create(content='What is 2+2?')
        self.alt1_correct = Alternative.objects.create(
            question=self.question1, content='4', option=1, is_correct=True
        )
        self.alt1_wrong = Alternative.objects.create(
            question=self.question1, content='5', option=2, is_correct=False
        )

        self.question2 = Question.objects.create(content='What is 3+3?')
        self.alt2_correct = Alternative.objects.create(
            question=self.question2, content='6', option=1, is_correct=True
        )

        ExamQuestion.objects.create(exam=self.exam, question=self.question1, number=1)
        ExamQuestion.objects.create(exam=self.exam, question=self.question2, number=2)

        self.submission = ExamSubmission.objects.create(exam=self.exam, student=self.student)
        ExamAnswer.objects.create(
            submission=self.submission,
            question=self.question1,
            alternative=self.alt1_correct,
            is_correct=True,
        )
        ExamAnswer.objects.create(
            submission=self.submission,
            question=self.question2,
            alternative=self.alt2_correct,
            is_correct=True,
        )

    def test_get_results_all_correct(self):
        url = reverse(
            'exam-submission-results',
            kwargs={'exam_id': self.exam.id, 'submission_id': self.submission.id},
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['submission_id'], self.submission.id)
        self.assertEqual(response.data['total_questions'], 2)
        self.assertEqual(response.data['correct_count'], 2)
        self.assertEqual(response.data['accuracy_percent'], 100.0)
        self.assertEqual(len(response.data['items']), 2)

    def test_get_results_partial_correct(self):
        self.submission.answers.filter(question=self.question1).update(
            alternative=self.alt1_wrong, is_correct=False
        )

        url = reverse(
            'exam-submission-results',
            kwargs={'exam_id': self.exam.id, 'submission_id': self.submission.id},
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['correct_count'], 1)
        self.assertEqual(response.data['accuracy_percent'], 50.0)

    def test_get_results_nonexistent_submission(self):
        url = reverse(
            'exam-submission-results',
            kwargs={'exam_id': self.exam.id, 'submission_id': 99999},
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_get_results_wrong_exam_id(self):
        url = reverse(
            'exam-submission-results',
            kwargs={'exam_id': 99999, 'submission_id': self.submission.id},
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_results_items_ordered_by_question_number(self):
        url = reverse(
            'exam-submission-results',
            kwargs={'exam_id': self.exam.id, 'submission_id': self.submission.id},
        )
        response = self.client.get(url)

        items = response.data['items']
        self.assertEqual(items[0]['question_number'], 1)
        self.assertEqual(items[1]['question_number'], 2)
