from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.views.generic import ListView, DetailView
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Count
from django.db import models
import json

from .models import Subject, QuestionPaper, Question, ExamSession, StudyProgress


def home(request):
    """Home page view"""
    return render(request, 'home.html')


@login_required
def question_paper_list(request):
    """List all question papers with filtering and search"""
    papers = QuestionPaper.objects.filter(is_approved=True)
    
    # Search functionality
    search_query = request.GET.get('search', '').strip()
    subject_filter = request.GET.get('subject')
    year_filter = request.GET.get('year')
    exam_type_filter = request.GET.get('exam_type')
    sort_by = request.GET.get('sort_by', 'year_desc')
    
    # Apply search
    if search_query:
        papers = papers.filter(
            Q(title__icontains=search_query) |
            Q(subject__name__icontains=search_query) |
            Q(subject__code__icontains=search_query)
        )
        
        # If no results found, trigger background scraping
        if not papers.exists():
            from scraper.scrapers import ScraperService
            try:
                # Start background scraping for the search term
                ScraperService.start_scraping_job(
                    'EDUCATION_GOV_ZA',
                    'https://www.education.gov.za/Curriculum/NationalSeniorCertificate(NSC)Examinations/NSCPastExaminationpapers.aspx',
                    search_term=search_query
                )
                messages.info(request, f'No papers found for "{search_query}". Searching in background...')
            except Exception as e:
                messages.warning(request, f'Search initiated but may take time to complete.')
    
    # Apply filters
    if subject_filter:
        papers = papers.filter(subject__name__icontains=subject_filter)
    if year_filter:
        papers = papers.filter(year=year_filter)
    if exam_type_filter:
        papers = papers.filter(exam_type=exam_type_filter)
    
    # Apply sorting
    if sort_by == 'year_desc':
        papers = papers.order_by('-year', 'subject__name')
    elif sort_by == 'year_asc':
        papers = papers.order_by('year', 'subject__name')
    elif sort_by == 'subject':
        papers = papers.order_by('subject__name', '-year')
    elif sort_by == 'title':
        papers = papers.order_by('title', '-year')
    elif sort_by == 'questions':
        papers = papers.annotate(question_count=Count('questions')).order_by('-question_count', '-year')
    else:
        papers = papers.order_by('-year', 'subject__name')
    
    # Get unique values for filter dropdowns
    subjects = Subject.objects.all().order_by('name')
    years = QuestionPaper.objects.filter(is_approved=True).values_list('year', flat=True).distinct().order_by('-year')
    exam_types = QuestionPaper.objects.filter(is_approved=True).values_list('exam_type', flat=True).distinct()
    
    # Get statistics
    total_papers = QuestionPaper.objects.filter(is_approved=True).count()
    total_subjects = Subject.objects.count()
    
    # Count PDF files
    import os
    pdf_dir = '/home/sonwabile/Desktop/Django/scraped_pdfs'
    total_pdfs = 0
    if os.path.exists(pdf_dir):
        total_pdfs = len([f for f in os.listdir(pdf_dir) if f.endswith('.pdf')])
    
    # Group papers by year for better display
    papers_by_year = {}
    for paper in papers:
        year = paper.year
        if year not in papers_by_year:
            papers_by_year[year] = []
        papers_by_year[year].append(paper)
    
    context = {
        'papers': papers,
        'papers_by_year': papers_by_year,
        'subjects': subjects,
        'years': years,
        'exam_types': exam_types,
        'total_papers': total_papers,
        'total_subjects': total_subjects,
        'total_pdfs': total_pdfs,
        'current_filters': {
            'subject': subject_filter,
            'year': year_filter,
            'exam_type': exam_type_filter,
            'sort_by': sort_by
        },
        'search_query': search_query,
    }
    
    return render(request, 'question_paper_list.html', context)


@login_required
def question_paper_detail(request, pk):
    """Detail view for a question paper"""
    paper = get_object_or_404(QuestionPaper, pk=pk)
    questions = paper.questions.all().order_by('question_number')
    
    # Get related papers (same subject, different years)
    related_papers = QuestionPaper.objects.filter(
        subject=paper.subject,
        is_approved=True
    ).exclude(pk=pk).order_by('-year')[:5]
    
    context = {
        'paper': paper,
        'questions': questions,
        'related_papers': related_papers
    }
    
    return render(request, 'question_paper_detail.html', context)


@login_required
def start_exam(request, paper_id):
    """Start a new exam session"""
    paper = get_object_or_404(QuestionPaper, pk=paper_id)
    
    if request.method == 'POST':
        # Create exam session
        session = ExamSession.objects.create(
            question_paper=paper,
            session_name=request.POST.get('session_name', 'Practice Session'),
            time_limit_minutes=int(request.POST.get('time_limit', 180)),
            randomize_questions=request.POST.get('randomize', 'on') == 'on',
            show_answers_immediately=request.POST.get('show_answers', 'off') == 'on'
        )
        
        # Redirect to exam simulator
        return redirect(f'/exam-simulator/?session_id={session.id}')
    
    context = {
        'paper': paper
    }
    
    return render(request, 'start_exam.html', context)


@login_required
def exam_simulator(request):
    """Exam simulator interface"""
    return render(request, 'exam_simulator.html')


@login_required
def study_mode(request):
    """Study mode interface"""
    # Get user's study progress
    progress = StudyProgress.objects.all()  # In real app, filter by user
    
    # Get recommended papers based on weak areas
    recommended_papers = QuestionPaper.objects.all()[:10]
    
    context = {
        'progress': progress,
        'recommended_papers': recommended_papers
    }
    
    return render(request, 'study_mode.html', context)


@login_required
def exam_results(request, session_id):
    """Display exam results"""
    session = get_object_or_404(ExamSession, pk=session_id)
    user_answers = session.user_answers.all()
    
    context = {
        'session': session,
        'user_answers': user_answers
    }
    
    return render(request, 'exam_results.html', context)


@csrf_exempt
def api_start_exam(request):
    """API endpoint to start an exam"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            paper_id = data.get('question_paper_id')
            
            paper = get_object_or_404(QuestionPaper, pk=paper_id)
            
            # Create exam session
            session = ExamSession.objects.create(
                question_paper=paper,
                session_name=data.get('session_name', 'Practice Session'),
                time_limit_minutes=data.get('time_limit_minutes', 180),
                randomize_questions=data.get('randomize_questions', True),
                show_answers_immediately=data.get('show_answers_immediately', False)
            )
            
            return JsonResponse({
                'success': True,
                'session_id': session.id,
                'redirect_url': f'/exam-simulator/?session_id={session.id}'
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=400)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)


@csrf_exempt
def api_submit_answer(request):
    """API endpoint to submit an answer"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            session_id = data.get('exam_session_id')
            question_id = data.get('question_id')
            selected_answer_id = data.get('selected_answer_id')
            user_answer_text = data.get('user_answer_text', '')
            
            session = get_object_or_404(ExamSession, pk=session_id)
            question = get_object_or_404(Question, pk=question_id)
            
            # Create or update user answer
            from .models import UserAnswer, Answer
            
            user_answer, created = UserAnswer.objects.get_or_create(
                exam_session=session,
                question=question
            )
            
            if selected_answer_id:
                selected_answer = get_object_or_404(Answer, pk=selected_answer_id)
                user_answer.selected_answer = selected_answer
                user_answer.is_correct = selected_answer.is_correct
                user_answer.marks_earned = question.marks if selected_answer.is_correct else 0
            else:
                user_answer.user_answer_text = user_answer_text
                user_answer.is_correct = False  # Default for manual review
                user_answer.marks_earned = 0
            
            user_answer.save()
            
            # Update session stats
            session.questions_answered = session.user_answers.count()
            session.correct_answers = session.user_answers.filter(is_correct=True).count()
            session.total_marks_earned = sum(ua.marks_earned for ua in session.user_answers.all())
            session.save()
            
            return JsonResponse({
                'success': True,
                'is_correct': user_answer.is_correct,
                'marks_earned': user_answer.marks_earned
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=400)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)


@csrf_exempt
def api_complete_exam(request, session_id):
    """API endpoint to complete an exam"""
    if request.method == 'POST':
        try:
            session = get_object_or_404(ExamSession, pk=session_id)
            session.is_active = False
            session.save()
            
            return JsonResponse({
                'success': True,
                'score_percentage': session.score_percentage,
                'total_marks_earned': session.total_marks_earned,
                'total_marks_possible': session.total_marks_possible
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=400)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)
