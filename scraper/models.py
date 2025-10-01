from django.db import models
from django.utils import timezone


class ScrapingJob(models.Model):
    """Model for tracking scraping jobs"""
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('RUNNING', 'Running'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
    ]
    
    SOURCE_CHOICES = [
        ('EDUCATION_GOV_ZA', 'education.gov.za'),
        ('WCED_EPORTAL', 'wcedeportal.co.za'),
    ]
    
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES)
    url = models.URLField()
    search_term = models.CharField(max_length=200, blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True)
    papers_scraped = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['-started_at']
    
    def __str__(self):
        return f"{self.get_source_display()} - {self.status}"


class ScrapedPaper(models.Model):
    """Model for storing scraped paper metadata"""
    job = models.ForeignKey(ScrapingJob, on_delete=models.CASCADE, related_name='scraped_papers')
    title = models.CharField(max_length=200)
    year = models.IntegerField()
    subject = models.CharField(max_length=100)
    exam_type = models.CharField(max_length=50)
    exam_period = models.CharField(max_length=50)
    paper_url = models.URLField()
    memo_url = models.URLField(blank=True)
    file_size = models.IntegerField(default=0)  # in bytes
    is_processed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-year', 'subject']
    
    def __str__(self):
        return f"{self.subject} {self.year} - {self.title}"
