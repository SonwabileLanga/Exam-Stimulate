from rest_framework import serializers
from .models import Subject, QuestionPaper, Question, Answer, ExamSession, UserAnswer, StudyProgress


class SubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = ['id', 'name', 'code', 'description', 'created_at']


class AnswerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Answer
        fields = ['id', 'answer_text', 'is_correct', 'explanation', 'image']


class QuestionSerializer(serializers.ModelSerializer):
    answers = AnswerSerializer(many=True, read_only=True)
    
    class Meta:
        model = Question
        fields = ['id', 'question_number', 'question_text', 'question_type', 
                 'difficulty', 'marks', 'image', 'answers']


class QuestionPaperSerializer(serializers.ModelSerializer):
    subject = SubjectSerializer(read_only=True)
    questions = QuestionSerializer(many=True, read_only=True)
    question_count = serializers.SerializerMethodField()
    
    class Meta:
        model = QuestionPaper
        fields = ['id', 'title', 'subject', 'year', 'exam_type', 'exam_period', 
                 'paper_number', 'total_marks', 'duration_minutes', 'question_count',
                 'question_paper_file', 'memo_file', 'is_scraped', 'created_at']
    
    def get_question_count(self, obj):
        return obj.questions.count()


class ExamSessionSerializer(serializers.ModelSerializer):
    question_paper = QuestionPaperSerializer(read_only=True)
    score_percentage = serializers.ReadOnlyField()
    is_completed = serializers.ReadOnlyField()
    
    class Meta:
        model = ExamSession
        fields = ['id', 'user', 'question_paper', 'session_name', 'time_limit_minutes',
                 'randomize_questions', 'show_answers_immediately', 'is_active',
                 'started_at', 'completed_at', 'total_questions', 'questions_answered',
                 'correct_answers', 'total_marks_earned', 'total_marks_possible',
                 'score_percentage', 'is_completed']


class UserAnswerSerializer(serializers.ModelSerializer):
    question = QuestionSerializer(read_only=True)
    selected_answer = AnswerSerializer(read_only=True)
    
    class Meta:
        model = UserAnswer
        fields = ['id', 'exam_session', 'question', 'selected_answer', 'user_answer_text',
                 'is_correct', 'marks_earned', 'answered_at']


class StudyProgressSerializer(serializers.ModelSerializer):
    subject = SubjectSerializer(read_only=True)
    accuracy_percentage = serializers.ReadOnlyField()
    
    class Meta:
        model = StudyProgress
        fields = ['id', 'user', 'subject', 'questions_studied', 'correct_answers',
                 'total_study_time_minutes', 'weak_topics', 'strong_topics',
                 'last_studied', 'accuracy_percentage']


class StartExamSerializer(serializers.Serializer):
    question_paper_id = serializers.IntegerField()
    session_name = serializers.CharField(max_length=200, required=False)
    time_limit_minutes = serializers.IntegerField(default=180)
    randomize_questions = serializers.BooleanField(default=True)
    show_answers_immediately = serializers.BooleanField(default=False)


class SubmitAnswerSerializer(serializers.Serializer):
    exam_session_id = serializers.IntegerField()
    question_id = serializers.IntegerField()
    selected_answer_id = serializers.IntegerField(required=False, allow_null=True)
    user_answer_text = serializers.CharField(required=False, allow_blank=True)
