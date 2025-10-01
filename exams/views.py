from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from django.db.models import Q, Count
from django.utils import timezone
import random

from .models import Subject, QuestionPaper, Question, Answer, ExamSession, UserAnswer, StudyProgress
from .serializers import (
    SubjectSerializer, QuestionPaperSerializer, QuestionSerializer,
    ExamSessionSerializer, UserAnswerSerializer, StudyProgressSerializer,
    StartExamSerializer, SubmitAnswerSerializer
)


class SubjectViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Subject.objects.all()
    serializer_class = SubjectSerializer


class QuestionPaperViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = QuestionPaper.objects.all()
    serializer_class = QuestionPaperSerializer
    
    def get_queryset(self):
        queryset = QuestionPaper.objects.all()
        subject = self.request.query_params.get('subject')
        year = self.request.query_params.get('year')
        exam_type = self.request.query_params.get('exam_type')
        
        if subject:
            queryset = queryset.filter(subject__name__icontains=subject)
        if year:
            queryset = queryset.filter(year=year)
        if exam_type:
            queryset = queryset.filter(exam_type=exam_type)
            
        return queryset.order_by('-year', 'subject__name')


class QuestionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Question.objects.all()
    serializer_class = QuestionSerializer


class QuestionListCreateView(APIView):
    def get(self, request):
        question_paper_id = request.query_params.get('question_paper_id')
        if question_paper_id:
            questions = Question.objects.filter(question_paper_id=question_paper_id)
        else:
            questions = Question.objects.all()
        
        serializer = QuestionSerializer(questions, many=True)
        return Response(serializer.data)


class QuestionDetailView(APIView):
    def get(self, request, pk):
        question = get_object_or_404(Question, pk=pk)
        serializer = QuestionSerializer(question)
        return Response(serializer.data)


class ExamSessionViewSet(viewsets.ModelViewSet):
    queryset = ExamSession.objects.all()
    serializer_class = ExamSessionSerializer
    
    def get_queryset(self):
        if self.request.user.is_authenticated:
            return ExamSession.objects.filter(user=self.request.user)
        return ExamSession.objects.none()
    
    @action(detail=True, methods=['post'])
    def start(self, request, pk=None):
        exam_session = self.get_object()
        if exam_session.is_active:
            return Response({'error': 'Exam session is already active'}, 
                          status=status.HTTP_400_BAD_REQUEST)
        
        exam_session.is_active = True
        exam_session.started_at = timezone.now()
        exam_session.save()
        
        return Response({'message': 'Exam session started'})
    
    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        exam_session = self.get_object()
        if not exam_session.is_active:
            return Response({'error': 'No active exam session'}, 
                          status=status.HTTP_400_BAD_REQUEST)
        
        exam_session.is_active = False
        exam_session.completed_at = timezone.now()
        exam_session.save()
        
        return Response({'message': 'Exam session completed'})


class StudyProgressViewSet(viewsets.ModelViewSet):
    queryset = StudyProgress.objects.all()
    serializer_class = StudyProgressSerializer
    
    def get_queryset(self):
        if self.request.user.is_authenticated:
            return StudyProgress.objects.filter(user=self.request.user)
        return StudyProgress.objects.none()


class StartExamView(APIView):
    def post(self, request):
        serializer = StartExamSerializer(data=request.data)
        if serializer.is_valid():
            question_paper = get_object_or_404(QuestionPaper, 
                                             id=serializer.validated_data['question_paper_id'])
            
            # Create exam session
            exam_session = ExamSession.objects.create(
                user=request.user if request.user.is_authenticated else None,
                question_paper=question_paper,
                session_name=serializer.validated_data.get('session_name', 'Practice Session'),
                time_limit_minutes=serializer.validated_data.get('time_limit_minutes', 180),
                randomize_questions=serializer.validated_data.get('randomize_questions', True),
                show_answers_immediately=serializer.validated_data.get('show_answers_immediately', False)
            )
            
            # Get questions for the exam
            questions = list(question_paper.questions.all())
            if serializer.validated_data.get('randomize_questions', True):
                random.shuffle(questions)
            
            exam_session.total_questions = len(questions)
            exam_session.total_marks_possible = sum(q.marks for q in questions)
            exam_session.save()
            
            # Return exam session with first question
            session_serializer = ExamSessionSerializer(exam_session)
            question_serializer = QuestionSerializer(questions[0]) if questions else None
            
            return Response({
                'exam_session': session_serializer.data,
                'current_question': question_serializer.data if question_serializer else None,
                'total_questions': len(questions)
            })
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class SubmitAnswerView(APIView):
    def post(self, request):
        serializer = SubmitAnswerSerializer(data=request.data)
        if serializer.is_valid():
            exam_session = get_object_or_404(ExamSession, 
                                           id=serializer.validated_data['exam_session_id'])
            question = get_object_or_404(Question, 
                                       id=serializer.validated_data['question_id'])
            
            if not exam_session.is_active:
                return Response({'error': 'Exam session is not active'}, 
                              status=status.HTTP_400_BAD_REQUEST)
            
            # Check if answer already exists
            user_answer, created = UserAnswer.objects.get_or_create(
                exam_session=exam_session,
                question=question
            )
            
            # Update answer
            selected_answer_id = serializer.validated_data.get('selected_answer_id')
            if selected_answer_id:
                selected_answer = get_object_or_404(Answer, id=selected_answer_id)
                user_answer.selected_answer = selected_answer
                user_answer.is_correct = selected_answer.is_correct
                user_answer.marks_earned = question.marks if selected_answer.is_correct else 0
            else:
                user_answer.user_answer_text = serializer.validated_data.get('user_answer_text', '')
                # For text answers, we'll need manual grading or AI evaluation
                user_answer.is_correct = False  # Default to False for manual review
                user_answer.marks_earned = 0
            
            user_answer.save()
            
            # Update exam session stats
            exam_session.questions_answered = exam_session.user_answers.count()
            exam_session.correct_answers = exam_session.user_answers.filter(is_correct=True).count()
            exam_session.total_marks_earned = sum(ua.marks_earned for ua in exam_session.user_answers.all())
            exam_session.save()
            
            # Update study progress
            if exam_session.user:
                study_progress, created = StudyProgress.objects.get_or_create(
                    user=exam_session.user,
                    subject=exam_session.question_paper.subject
                )
                study_progress.questions_studied += 1
                if user_answer.is_correct:
                    study_progress.correct_answers += 1
                study_progress.save()
            
            return Response({
                'message': 'Answer submitted successfully',
                'is_correct': user_answer.is_correct,
                'marks_earned': user_answer.marks_earned
            })
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CompleteExamView(APIView):
    def post(self, request):
        exam_session_id = request.data.get('exam_session_id')
        if not exam_session_id:
            return Response({'error': 'exam_session_id is required'}, 
                          status=status.HTTP_400_BAD_REQUEST)
        
        exam_session = get_object_or_404(ExamSession, id=exam_session_id)
        
        if not exam_session.is_active:
            return Response({'error': 'Exam session is not active'}, 
                          status=status.HTTP_400_BAD_REQUEST)
        
        exam_session.is_active = False
        exam_session.completed_at = timezone.now()
        exam_session.save()
        
        # Calculate final results
        session_serializer = ExamSessionSerializer(exam_session)
        
        return Response({
            'message': 'Exam completed successfully',
            'results': session_serializer.data
        })
