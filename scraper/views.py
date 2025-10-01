from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from .models import ScrapingJob, ScrapedPaper
from .scrapers import ScraperService
from .serializers import ScrapingJobSerializer, ScrapedPaperSerializer


@api_view(['POST'])
def start_scraping(request):
    """Start a new scraping job"""
    source = request.data.get('source')
    url = request.data.get('url')
    
    if not source or not url:
        return Response(
            {'error': 'source and url are required'}, 
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        job = ScraperService.start_scraping_job(source, url)
        serializer = ScrapingJobSerializer(job)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    except Exception as e:
        return Response(
            {'error': str(e)}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
def scraping_jobs(request):
    """Get all scraping jobs"""
    jobs = ScrapingJob.objects.all().order_by('-started_at')
    serializer = ScrapingJobSerializer(jobs, many=True)
    return Response(serializer.data)


@api_view(['GET'])
def scraping_job_detail(request, job_id):
    """Get details of a specific scraping job"""
    job = get_object_or_404(ScrapingJob, id=job_id)
    serializer = ScrapingJobSerializer(job)
    return Response(serializer.data)


@api_view(['POST'])
def process_scraped_papers(request):
    """Process scraped papers and create QuestionPaper objects"""
    try:
        ScraperService.process_scraped_papers()
        return Response({'message': 'Scraped papers processed successfully'})
    except Exception as e:
        return Response(
            {'error': str(e)}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
def scraped_papers(request):
    """Get all scraped papers"""
    papers = ScrapedPaper.objects.all().order_by('-year', 'subject')
    serializer = ScrapedPaperSerializer(papers, many=True)
    return Response(serializer.data)


@api_view(['GET'])
def scraped_papers_by_job(request, job_id):
    """Get scraped papers for a specific job"""
    job = get_object_or_404(ScrapingJob, id=job_id)
    papers = job.scraped_papers.all().order_by('-year', 'subject')
    serializer = ScrapedPaperSerializer(papers, many=True)
    return Response(serializer.data)
