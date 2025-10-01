from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views, views_frontend, auth_views

router = DefaultRouter()
router.register(r'subjects', views.SubjectViewSet)
router.register(r'question-papers', views.QuestionPaperViewSet)
router.register(r'exam-sessions', views.ExamSessionViewSet)
router.register(r'study-progress', views.StudyProgressViewSet)

urlpatterns = [
    # Home page
    path('', views_frontend.home, name='home'),
    
    # Authentication
    path('login/', auth_views.CustomLoginView.as_view(), name='login'),
    path('register/', auth_views.register, name='register'),
    path('logout/', auth_views.logout_view, name='logout'),
    path('profile/', auth_views.profile, name='profile'),
    path('dashboard/', auth_views.dashboard, name='dashboard'),
    
    # API endpoints
    path('api/', include(router.urls)),
    path('api/questions/', views.QuestionListCreateView.as_view(), name='question-list'),
    path('api/questions/<int:pk>/', views.QuestionDetailView.as_view(), name='question-detail'),
    path('api/start-exam/', views.StartExamView.as_view(), name='start-exam'),
    path('api/submit-answer/', views.SubmitAnswerView.as_view(), name='submit-answer'),
    path('api/complete-exam/', views.CompleteExamView.as_view(), name='complete-exam'),
    
    # Frontend views (require authentication)
    path('question-papers/', views_frontend.question_paper_list, name='question-paper-list'),
    path('question-papers/<int:pk>/', views_frontend.question_paper_detail, name='question-paper-detail'),
    path('start-exam/<int:paper_id>/', views_frontend.start_exam, name='start-exam-frontend'),
    path('exam-simulator/', views_frontend.exam_simulator, name='exam-simulator'),
    path('study-mode/', views_frontend.study_mode, name='study-mode'),
    path('exam-results/<int:session_id>/', views_frontend.exam_results, name='exam-results'),
]
