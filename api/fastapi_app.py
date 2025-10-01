from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Optional
import os
import django
from django.conf import settings

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'exam_simulator.settings')
django.setup()

from exams.models import Subject, QuestionPaper, Question, Answer, ExamSession, UserAnswer, StudyProgress
from scraper.models import ScrapingJob, ScrapedPaper
from scraper.scrapers import ScraperService

# FastAPI app
app = FastAPI(
    title="Exam Simulator API",
    description="API for the South African Exam Simulator Application",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this properly for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic models
class SubjectResponse(BaseModel):
    id: int
    name: str
    code: str
    description: str

class AnswerResponse(BaseModel):
    id: int
    answer_text: str
    is_correct: bool
    explanation: str

class QuestionResponse(BaseModel):
    id: int
    question_number: str
    question_text: str
    question_type: str
    difficulty: str
    marks: int
    answers: List[AnswerResponse]

class QuestionPaperResponse(BaseModel):
    id: int
    title: str
    subject: SubjectResponse
    year: int
    exam_type: str
    exam_period: str
    paper_number: int
    total_marks: int
    duration_minutes: int
    question_count: int
    is_scraped: bool

class ExamSessionResponse(BaseModel):
    id: int
    session_name: str
    question_paper: QuestionPaperResponse
    time_limit_minutes: int
    randomize_questions: bool
    show_answers_immediately: bool
    is_active: bool
    total_questions: int
    questions_answered: int
    correct_answers: int
    total_marks_earned: int
    total_marks_possible: int
    score_percentage: float

class StartExamRequest(BaseModel):
    question_paper_id: int
    session_name: Optional[str] = "Practice Session"
    time_limit_minutes: Optional[int] = 180
    randomize_questions: Optional[bool] = True
    show_answers_immediately: Optional[bool] = False

class SubmitAnswerRequest(BaseModel):
    exam_session_id: int
    question_id: int
    selected_answer_id: Optional[int] = None
    user_answer_text: Optional[str] = ""

class ScrapingJobResponse(BaseModel):
    id: int
    source: str
    url: str
    status: str
    papers_scraped: int
    started_at: str
    completed_at: Optional[str] = None
    error_message: Optional[str] = None

# API Routes

@app.get("/")
async def root():
    return {"message": "Exam Simulator API", "version": "1.0.0"}

@app.get("/subjects", response_model=List[SubjectResponse])
async def get_subjects():
    """Get all subjects"""
    subjects = Subject.objects.all()
    return [SubjectResponse(
        id=subject.id,
        name=subject.name,
        code=subject.code,
        description=subject.description
    ) for subject in subjects]

@app.get("/question-papers", response_model=List[QuestionPaperResponse])
async def get_question_papers(
    subject: Optional[str] = None,
    year: Optional[int] = None,
    exam_type: Optional[str] = None
):
    """Get question papers with optional filtering"""
    queryset = QuestionPaper.objects.all()
    
    if subject:
        queryset = queryset.filter(subject__name__icontains=subject)
    if year:
        queryset = queryset.filter(year=year)
    if exam_type:
        queryset = queryset.filter(exam_type=exam_type)
    
    papers = queryset.order_by('-year', 'subject__name')
    
    return [QuestionPaperResponse(
        id=paper.id,
        title=paper.title,
        subject=SubjectResponse(
            id=paper.subject.id,
            name=paper.subject.name,
            code=paper.subject.code,
            description=paper.subject.description
        ),
        year=paper.year,
        exam_type=paper.exam_type,
        exam_period=paper.exam_period,
        paper_number=paper.paper_number,
        total_marks=paper.total_marks,
        duration_minutes=paper.duration_minutes,
        question_count=paper.questions.count(),
        is_scraped=paper.is_scraped
    ) for paper in papers]

@app.get("/question-papers/{paper_id}/questions", response_model=List[QuestionResponse])
async def get_questions(paper_id: int):
    """Get questions for a specific question paper"""
    try:
        paper = QuestionPaper.objects.get(id=paper_id)
        questions = paper.questions.all().order_by('question_number')
        
        return [QuestionResponse(
            id=question.id,
            question_number=question.question_number,
            question_text=question.question_text,
            question_type=question.question_type,
            difficulty=question.difficulty,
            marks=question.marks,
            answers=[AnswerResponse(
                id=answer.id,
                answer_text=answer.answer_text,
                is_correct=answer.is_correct,
                explanation=answer.explanation
            ) for answer in question.answers.all()]
        ) for question in questions]
    except QuestionPaper.DoesNotExist:
        raise HTTPException(status_code=404, detail="Question paper not found")

@app.post("/start-exam", response_model=ExamSessionResponse)
async def start_exam(request: StartExamRequest):
    """Start a new exam session"""
    try:
        question_paper = QuestionPaper.objects.get(id=request.question_paper_id)
        
        # Create exam session
        exam_session = ExamSession.objects.create(
            question_paper=question_paper,
            session_name=request.session_name,
            time_limit_minutes=request.time_limit_minutes,
            randomize_questions=request.randomize_questions,
            show_answers_immediately=request.show_answers_immediately
        )
        
        # Get questions for the exam
        questions = list(question_paper.questions.all())
        if request.randomize_questions:
            import random
            random.shuffle(questions)
        
        exam_session.total_questions = len(questions)
        exam_session.total_marks_possible = sum(q.marks for q in questions)
        exam_session.save()
        
        return ExamSessionResponse(
            id=exam_session.id,
            session_name=exam_session.session_name,
            question_paper=QuestionPaperResponse(
                id=question_paper.id,
                title=question_paper.title,
                subject=SubjectResponse(
                    id=question_paper.subject.id,
                    name=question_paper.subject.name,
                    code=question_paper.subject.code,
                    description=question_paper.subject.description
                ),
                year=question_paper.year,
                exam_type=question_paper.exam_type,
                exam_period=question_paper.exam_period,
                paper_number=question_paper.paper_number,
                total_marks=question_paper.total_marks,
                duration_minutes=question_paper.duration_minutes,
                question_count=question_paper.questions.count(),
                is_scraped=question_paper.is_scraped
            ),
            time_limit_minutes=exam_session.time_limit_minutes,
            randomize_questions=exam_session.randomize_questions,
            show_answers_immediately=exam_session.show_answers_immediately,
            is_active=exam_session.is_active,
            total_questions=exam_session.total_questions,
            questions_answered=exam_session.questions_answered,
            correct_answers=exam_session.correct_answers,
            total_marks_earned=exam_session.total_marks_earned,
            total_marks_possible=exam_session.total_marks_possible,
            score_percentage=exam_session.score_percentage
        )
    except QuestionPaper.DoesNotExist:
        raise HTTPException(status_code=404, detail="Question paper not found")

@app.post("/submit-answer")
async def submit_answer(request: SubmitAnswerRequest):
    """Submit an answer for a question"""
    try:
        exam_session = ExamSession.objects.get(id=request.exam_session_id)
        question = Question.objects.get(id=request.question_id)
        
        if not exam_session.is_active:
            raise HTTPException(status_code=400, detail="Exam session is not active")
        
        # Check if answer already exists
        user_answer, created = UserAnswer.objects.get_or_create(
            exam_session=exam_session,
            question=question
        )
        
        # Update answer
        if request.selected_answer_id:
            selected_answer = Answer.objects.get(id=request.selected_answer_id)
            user_answer.selected_answer = selected_answer
            user_answer.is_correct = selected_answer.is_correct
            user_answer.marks_earned = question.marks if selected_answer.is_correct else 0
        else:
            user_answer.user_answer_text = request.user_answer_text
            user_answer.is_correct = False  # Default to False for manual review
            user_answer.marks_earned = 0
        
        user_answer.save()
        
        # Update exam session stats
        exam_session.questions_answered = exam_session.user_answers.count()
        exam_session.correct_answers = exam_session.user_answers.filter(is_correct=True).count()
        exam_session.total_marks_earned = sum(ua.marks_earned for ua in exam_session.user_answers.all())
        exam_session.save()
        
        return {
            "message": "Answer submitted successfully",
            "is_correct": user_answer.is_correct,
            "marks_earned": user_answer.marks_earned
        }
    except ExamSession.DoesNotExist:
        raise HTTPException(status_code=404, detail="Exam session not found")
    except Question.DoesNotExist:
        raise HTTPException(status_code=404, detail="Question not found")
    except Answer.DoesNotExist:
        raise HTTPException(status_code=404, detail="Answer not found")

@app.post("/complete-exam/{session_id}")
async def complete_exam(session_id: int):
    """Complete an exam session"""
    try:
        exam_session = ExamSession.objects.get(id=session_id)
        
        if not exam_session.is_active:
            raise HTTPException(status_code=400, detail="Exam session is not active")
        
        exam_session.is_active = False
        exam_session.save()
        
        return {
            "message": "Exam completed successfully",
            "score_percentage": exam_session.score_percentage,
            "total_marks_earned": exam_session.total_marks_earned,
            "total_marks_possible": exam_session.total_marks_possible
        }
    except ExamSession.DoesNotExist:
        raise HTTPException(status_code=404, detail="Exam session not found")

@app.post("/scraping/start", response_model=ScrapingJobResponse)
async def start_scraping(source: str, url: str):
    """Start a scraping job"""
    try:
        job = ScraperService.start_scraping_job(source, url)
        return ScrapingJobResponse(
            id=job.id,
            source=job.source,
            url=job.url,
            status=job.status,
            papers_scraped=job.papers_scraped,
            started_at=job.started_at.isoformat(),
            completed_at=job.completed_at.isoformat() if job.completed_at else None,
            error_message=job.error_message
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/scraping/jobs", response_model=List[ScrapingJobResponse])
async def get_scraping_jobs():
    """Get all scraping jobs"""
    jobs = ScrapingJob.objects.all().order_by('-started_at')
    return [ScrapingJobResponse(
        id=job.id,
        source=job.source,
        url=job.url,
        status=job.status,
        papers_scraped=job.papers_scraped,
        started_at=job.started_at.isoformat(),
        completed_at=job.completed_at.isoformat() if job.completed_at else None,
        error_message=job.error_message
    ) for job in jobs]

@app.post("/scraping/process")
async def process_scraped_papers():
    """Process scraped papers and create QuestionPaper objects"""
    try:
        ScraperService.process_scraped_papers()
        return {"message": "Scraped papers processed successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
