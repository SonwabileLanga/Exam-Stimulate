from django.core.management.base import BaseCommand
from django.utils import timezone
from exams.models import Subject, QuestionPaper, Question, Answer
from scraper.scrapers import ScraperService
import time
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Run background scraper to automatically fetch question papers'

    def add_arguments(self, parser):
        parser.add_argument(
            '--interval',
            type=int,
            default=3600,  # 1 hour default
            help='Scraping interval in seconds (default: 3600)'
        )
        parser.add_argument(
            '--once',
            action='store_true',
            help='Run scraping once and exit'
        )

    def handle(self, *args, **options):
        interval = options['interval']
        run_once = options['once']
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Starting background scraper (interval: {interval}s)'
            )
        )
        
        if run_once:
            self.run_scraping_cycle()
        else:
            while True:
                try:
                    self.run_scraping_cycle()
                    self.stdout.write(f'Sleeping for {interval} seconds...')
                    time.sleep(interval)
                except KeyboardInterrupt:
                    self.stdout.write(self.style.WARNING('Scraper stopped by user'))
                    break
                except Exception as e:
                    self.stdout.write(
                        self.style.ERROR(f'Scraping error: {e}')
                    )
                    time.sleep(60)  # Wait 1 minute before retrying

    def run_scraping_cycle(self):
        """Run one complete scraping cycle"""
        self.stdout.write('Starting scraping cycle...')
        
        # Scrape from education.gov.za
        try:
            self.stdout.write('Scraping education.gov.za...')
            job1 = ScraperService.start_scraping_job(
                'EDUCATION_GOV_ZA',
                'https://www.education.gov.za/Curriculum/NationalSeniorCertificate(NSC)Examinations/NSCPastExaminationpapers.aspx'
            )
            self.stdout.write(f'Started job: {job1.id}')
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Failed to start education.gov.za job: {e}'))
        
        # Scrape from wcedeportal.co.za
        try:
            self.stdout.write('Scraping wcedeportal.co.za...')
            job2 = ScraperService.start_scraping_job(
                'WCED_EPORTAL',
                'https://www.wcedeportal.co.za/past-papers'
            )
            self.stdout.write(f'Started job: {job2.id}')
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Failed to start wcedeportal.co.za job: {e}'))
        
        # Process scraped papers
        try:
            self.stdout.write('Processing scraped papers...')
            ScraperService.process_scraped_papers()
            self.stdout.write('Scraped papers processed successfully')
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Failed to process papers: {e}'))
        
        # Auto-approve papers (you can modify this logic)
        try:
            self.auto_approve_papers()
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Failed to auto-approve papers: {e}'))

    def auto_approve_papers(self):
        """Auto-approve certain types of papers"""
        # Auto-approve official NSC papers from recent years
        recent_papers = QuestionPaper.objects.filter(
            is_scraped=True,
            is_approved=False,
            exam_type='NSC',
            year__gte=2020
        )
        
        approved_count = 0
        for paper in recent_papers:
            paper.is_approved = True
            paper.save()
            approved_count += 1
        
        if approved_count > 0:
            self.stdout.write(f'Auto-approved {approved_count} papers')
