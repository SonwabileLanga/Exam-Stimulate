from django.urls import path
from . import views

urlpatterns = [
    path('start/', views.start_scraping, name='start_scraping'),
    path('jobs/', views.scraping_jobs, name='scraping_jobs'),
    path('jobs/<int:job_id>/', views.scraping_job_detail, name='scraping_job_detail'),
    path('process/', views.process_scraped_papers, name='process_scraped_papers'),
    path('papers/', views.scraped_papers, name='scraped_papers'),
    path('papers/job/<int:job_id>/', views.scraped_papers_by_job, name='scraped_papers_by_job'),
]
