#!/usr/bin/env python3
"""
Demo script to show how to use the scraper functionality
"""

import os
import sys
import django
from pathlib import Path

# Add the project directory to Python path
project_dir = Path(__file__).parent
sys.path.insert(0, str(project_dir))

# Set Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'exam_simulator.settings')
django.setup()

def demo_scraping():
    """Demonstrate the scraping functionality"""
    print("=" * 60)
    print("South African Exam Simulator - Scraper Demo")
    print("=" * 60)
    
    try:
        from scraper.scrapers import ScraperService
        from scraper.models import ScrapingJob
        
        print("Available scraping sources:")
        print("1. education.gov.za - Official DBE past papers")
        print("2. wcedeportal.co.za - Western Cape Education Department")
        
        print("\nNote: This is a demo. In a real scenario, you would:")
        print("1. Start a scraping job via the web interface")
        print("2. Monitor progress in the admin panel")
        print("3. Process scraped papers to make them available")
        
        # Show how to start a scraping job programmatically
        print("\nTo start scraping programmatically:")
        print("```python")
        print("from scraper.scrapers import ScraperService")
        print("")
        print("# Start scraping from education.gov.za")
        print("job = ScraperService.start_scraping_job(")
        print("    source='EDUCATION_GOV_ZA',")
        print("    url='https://www.education.gov.za/...'")
        print(")")
        print("")
        print("# Process scraped papers")
        print("ScraperService.process_scraped_papers()")
        print("```")
        
        # Show existing scraping jobs
        jobs = ScrapingJob.objects.all().order_by('-started_at')[:5]
        if jobs:
            print(f"\nRecent scraping jobs ({len(jobs)}):")
            for job in jobs:
                status_icon = "✓" if job.status == "COMPLETED" else "⏳" if job.status == "RUNNING" else "✗"
                print(f"  {status_icon} {job.get_source_display()} - {job.status} - {job.papers_scraped} papers")
        else:
            print("\nNo scraping jobs found. Start scraping via the web interface!")
        
        print("\n" + "=" * 60)
        print("Demo completed successfully!")
        print("Visit http://localhost:8000 to use the web interface")
        
    except Exception as e:
        print(f"Demo failed: {e}")
        return 1
    
    return 0

if __name__ == '__main__':
    sys.exit(demo_scraping())
