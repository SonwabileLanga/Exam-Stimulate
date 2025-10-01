from rest_framework import serializers
from .models import ScrapingJob, ScrapedPaper


class ScrapingJobSerializer(serializers.ModelSerializer):
    class Meta:
        model = ScrapingJob
        fields = ['id', 'source', 'url', 'status', 'started_at', 'completed_at', 
                 'error_message', 'papers_scraped']


class ScrapedPaperSerializer(serializers.ModelSerializer):
    class Meta:
        model = ScrapedPaper
        fields = ['id', 'job', 'title', 'year', 'subject', 'exam_type', 'exam_period',
                 'paper_url', 'memo_url', 'file_size', 'is_processed', 'created_at']
