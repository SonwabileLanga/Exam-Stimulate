from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class UserProfile(models.Model):
    """Extended user profile with role and grade information"""
    ROLE_CHOICES = [
        ('STUDENT', 'Student'),
        ('TEACHER', 'Teacher'),
        ('ADMIN', 'Administrator'),
    ]
    
    GRADE_CHOICES = [
        ('GRADE_8', 'Grade 8'),
        ('GRADE_9', 'Grade 9'),
        ('GRADE_10', 'Grade 10'),
        ('GRADE_11', 'Grade 11'),
        ('GRADE_12', 'Grade 12'),
        ('TEACHER', 'Teacher'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='STUDENT')
    grade = models.CharField(max_length=20, choices=GRADE_CHOICES, default='GRADE_12')
    school_name = models.CharField(max_length=200, blank=True)
    phone_number = models.CharField(max_length=20, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()} ({self.get_grade_display()})"


class Subject(models.Model):
    """Model for different subjects like Mathematics, Physics, etc."""
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=10, unique=True)
    description = models.TextField(blank=True)
    grade_levels = models.JSONField(default=list, blank=True)  # List of applicable grades
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return self.name


class QuestionPaper(models.Model):
    """Model for storing question papers from different sources"""
    EXAM_TYPES = [
        ('NSC', 'National Senior Certificate'),
        ('SC', 'Senior Certificate'),
        ('EXEMPLAR', 'Exemplar'),
        ('COMMON', 'Common Paper'),
    ]
    
    EXAM_PERIODS = [
        ('NOVEMBER', 'November'),
        ('MAY_JUNE', 'May/June'),
        ('FEB_MARCH', 'February/March'),
        ('SEPTEMBER', 'September'),
    ]
    
    title = models.CharField(max_length=200)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='question_papers')
    year = models.IntegerField()
    exam_type = models.CharField(max_length=20, choices=EXAM_TYPES)
    exam_period = models.CharField(max_length=20, choices=EXAM_PERIODS)
    paper_number = models.IntegerField(default=1)  # For papers with multiple parts
    
    # Source information
    source_url = models.URLField(blank=True)
    source_name = models.CharField(max_length=100, default='education.gov.za')
    
    # File storage
    question_paper_file = models.FileField(upload_to='question_papers/', blank=True, null=True)
    memo_file = models.FileField(upload_to='memos/', blank=True, null=True)
    
    # Metadata
    total_marks = models.IntegerField(default=0)
    duration_minutes = models.IntegerField(default=180)  # Default 3 hours
    is_scraped = models.BooleanField(default=False)
    is_approved = models.BooleanField(default=False)  # Admin approval required
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-year', 'subject', 'exam_period']
        unique_together = ['subject', 'year', 'exam_type', 'exam_period', 'paper_number']
    
    def __str__(self):
        return f"{self.subject.name} {self.year} {self.get_exam_period_display()}"


class Question(models.Model):
    """Model for individual questions within a question paper"""
    QUESTION_TYPES = [
        ('MULTIPLE_CHOICE', 'Multiple Choice'),
        ('SHORT_ANSWER', 'Short Answer'),
        ('LONG_ANSWER', 'Long Answer'),
        ('CALCULATION', 'Calculation'),
        ('ESSAY', 'Essay'),
    ]
    
    DIFFICULTY_LEVELS = [
        ('EASY', 'Easy'),
        ('MEDIUM', 'Medium'),
        ('HARD', 'Hard'),
    ]
    
    question_paper = models.ForeignKey(QuestionPaper, on_delete=models.CASCADE, related_name='questions')
    question_number = models.CharField(max_length=10)  # e.g., "1.1", "2", "3(a)"
    question_text = models.TextField()
    question_type = models.CharField(max_length=20, choices=QUESTION_TYPES, default='SHORT_ANSWER')
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_LEVELS, default='MEDIUM')
    marks = models.IntegerField(default=1)
    image = models.ImageField(upload_to='question_images/', blank=True, null=True)
    is_scraped = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['question_number']
    
    def __str__(self):
        return f"Q{self.question_number}: {self.question_text[:50]}..."


class Answer(models.Model):
    """Model for storing answers to questions"""
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='answers')
    answer_text = models.TextField()
    is_correct = models.BooleanField(default=True)
    explanation = models.TextField(blank=True)
    image = models.ImageField(upload_to='answer_images/', blank=True, null=True)
    is_scraped = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Answer for Q{self.question.question_number}"


class ExamSession(models.Model):
    """Model for tracking exam simulation sessions"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='exam_sessions', null=True, blank=True)
    question_paper = models.ForeignKey(QuestionPaper, on_delete=models.CASCADE)
    session_name = models.CharField(max_length=200, default='Practice Session')
    
    # Session settings
    time_limit_minutes = models.IntegerField(default=180)
    randomize_questions = models.BooleanField(default=True)
    show_answers_immediately = models.BooleanField(default=False)
    
    # Session state
    is_active = models.BooleanField(default=True)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Results
    total_questions = models.IntegerField(default=0)
    questions_answered = models.IntegerField(default=0)
    correct_answers = models.IntegerField(default=0)
    total_marks_earned = models.IntegerField(default=0)
    total_marks_possible = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['-started_at']
    
    def __str__(self):
        username = self.user.username if self.user else "Anonymous"
        return f"{username} - {self.question_paper} ({self.session_name})"
    
    @property
    def score_percentage(self):
        if self.total_marks_possible == 0:
            return 0
        return round((self.total_marks_earned / self.total_marks_possible) * 100, 2)
    
    @property
    def is_completed(self):
        return self.completed_at is not None


class UserAnswer(models.Model):
    """Model for storing user's answers during exam sessions"""
    exam_session = models.ForeignKey(ExamSession, on_delete=models.CASCADE, related_name='user_answers')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_answer = models.ForeignKey(Answer, on_delete=models.CASCADE, null=True, blank=True)
    user_answer_text = models.TextField(blank=True)
    is_correct = models.BooleanField(default=False)
    marks_earned = models.IntegerField(default=0)
    answered_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['exam_session', 'question']
    
    def __str__(self):
        username = self.exam_session.user.username if self.exam_session.user else "Anonymous"
        return f"{username} - Q{self.question.question_number}"


class StudyProgress(models.Model):
    """Model for tracking user's study progress"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='study_progress', null=True, blank=True)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    
    # Progress tracking
    questions_studied = models.IntegerField(default=0)
    correct_answers = models.IntegerField(default=0)
    total_study_time_minutes = models.IntegerField(default=0)
    
    # Weak areas tracking
    weak_topics = models.JSONField(default=list, blank=True)
    strong_topics = models.JSONField(default=list, blank=True)
    
    last_studied = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'subject']
    
    def __str__(self):
        username = self.user.username if self.user else "Anonymous"
        return f"{username} - {self.subject.name} Progress"
    
    @property
    def accuracy_percentage(self):
        if self.questions_studied == 0:
            return 0
        return round((self.correct_answers / self.questions_studied) * 100, 2)