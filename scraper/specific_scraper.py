import requests
from bs4 import BeautifulSoup
import re
from urllib.parse import urljoin, urlparse
import os
from django.utils import timezone
from .models import ScrapingJob, ScrapedPaper
from exams.models import Subject, QuestionPaper
import logging
import time
import random

logger = logging.getLogger(__name__)

class SpecificURLScraper:
    """Scraper for specific education.gov.za URLs"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
        self.session.timeout = 30
        
        # Create upload directory
        self.upload_dir = '/home/sonwabile/Desktop/Django/scraped_pdfs'
        os.makedirs(self.upload_dir, exist_ok=True)
    
    def make_request(self, url, max_retries=3, delay=2):
        """Make a request with retry logic and error handling"""
        for attempt in range(max_retries):
            try:
                # Add random delay to avoid being blocked
                if attempt > 0:
                    time.sleep(delay + random.uniform(0, 2))
                
                logger.info(f"Making request to {url} (attempt {attempt + 1})")
                response = self.session.get(url, timeout=30)
                response.raise_for_status()
                return response
                
            except requests.exceptions.ConnectionError as e:
                logger.warning(f"Connection error on attempt {attempt + 1}: {e}")
                if attempt == max_retries - 1:
                    raise
                    
            except requests.exceptions.Timeout as e:
                logger.warning(f"Timeout error on attempt {attempt + 1}: {e}")
                if attempt == max_retries - 1:
                    raise
                    
            except requests.exceptions.RequestException as e:
                logger.warning(f"Request error on attempt {attempt + 1}: {e}")
                if attempt == max_retries - 1:
                    raise
                
        return None
    
    def download_pdf(self, pdf_url, filename):
        """Download PDF and save to upload directory"""
        try:
            logger.info(f"Downloading PDF: {pdf_url}")
            response = self.make_request(pdf_url)
            if not response:
                return None
            
            file_path = os.path.join(self.upload_dir, filename)
            with open(file_path, 'wb') as f:
                f.write(response.content)
            
            logger.info(f"PDF saved to: {file_path}")
            return file_path
            
        except Exception as e:
            logger.error(f"Error downloading PDF {pdf_url}: {e}")
            return None
    
    def scrape_specific_url(self, url):
        """Scrape the specific 2011 February/March examination papers URL"""
        logger.info(f"Starting scrape of specific URL: {url}")
        
        # Create scraping job
        job = ScrapingJob.objects.create(
            source='EDUCATION_GOV_ZA',
            url=url,
            status='RUNNING'
        )
        
        try:
            # Get the main page
            response = self.make_request(url)
            if not response:
                job.status = 'FAILED'
                job.error_message = "Failed to fetch main page"
                job.save()
                return False
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Find all tables that contain paper links
            tables = soup.find_all('table')
            logger.info(f"Found {len(tables)} tables")
            
            downloaded_files = []
            file_counter = 1
            
            for table in tables:
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 2:  # At least 2 cells (title and link)
                        # Get the text content to identify the paper
                        row_text = ' '.join([cell.get_text(strip=True) for cell in cells])
                        
                        # Look for download links in this row
                        download_links = row.find_all('a', href=re.compile(r'LinkClick\.aspx.*forcedownload=true'))
                        
                        for link in download_links:
                            try:
                                # Get the full URL
                                pdf_url = urljoin(url, link['href'])
                                
                                # Get the paper title from the row text
                                paper_title = row_text.replace('Download', '').strip()
                                if not paper_title:
                                    paper_title = f"Paper {file_counter}"
                                
                                # Clean filename
                                safe_filename = re.sub(r'[^\w\s-]', '', paper_title)
                                safe_filename = re.sub(r'[-\s]+', '-', safe_filename)
                                filename = f"2011_Feb_March_{file_counter:02d}_{safe_filename}.pdf"
                                
                                logger.info(f"Processing: {paper_title} -> {filename}")
                                
                                # Download PDF
                                file_path = self.download_pdf(pdf_url, filename)
                                if file_path:
                                    downloaded_files.append({
                                        'url': pdf_url,
                                        'title': paper_title,
                                        'filename': filename,
                                        'file_path': file_path
                                    })
                                    
                                    # Create scraped paper record
                                    subject_name = self.extract_subject_from_title(paper_title)
                                    subject, created = Subject.objects.get_or_create(
                                        name=subject_name,
                                        defaults={'code': subject_name.upper()[:10]}
                                    )
                                    
                                    scraped_paper = ScrapedPaper.objects.create(
                                        job=job,
                                        title=paper_title,
                                        year=2011,
                                        subject=subject,
                                        exam_type='NSC',
                                        exam_period='FEB_MARCH',
                                        paper_url=pdf_url,
                                        file_size=os.path.getsize(file_path) if os.path.exists(file_path) else 0
                                    )
                                    
                                    logger.info(f"Created scraped paper: {subject_name} 2011 - {paper_title}")
                                    
                                    # Convert to QuestionPaper
                                    question_paper = QuestionPaper.objects.create(
                                        title=paper_title,
                                        subject=subject,
                                        year=2011,
                                        exam_type='NSC',
                                        exam_period='FEB_MARCH',
                                        source_url=pdf_url,
                                        source_name='education.gov.za',
                                        is_scraped=True,
                                        is_approved=True
                                    )
                                    
                                    logger.info(f"Created question paper: {question_paper.title}")
                                    
                                    file_counter += 1
                                
                                # Small delay between downloads
                                time.sleep(2)
                                
                            except Exception as e:
                                logger.error(f"Error processing link {link}: {e}")
                                continue
            
            job.status = 'COMPLETED'
            job.completed_at = timezone.now()
            job.papers_scraped = len(downloaded_files)
            job.save()
            
            logger.info(f"Scraping completed. Downloaded {len(downloaded_files)} PDFs")
            return downloaded_files
            
        except Exception as e:
            logger.error(f"Error during scraping: {e}")
            job.status = 'FAILED'
            job.error_message = str(e)
            job.completed_at = timezone.now()
            job.save()
            return False
    
    def extract_subject_from_title(self, title):
        """Extract subject name from PDF title"""
        # Common subject patterns
        subjects = [
            'Mathematics', 'English', 'Afrikaans', 'Physical Sciences', 'Life Sciences',
            'History', 'Geography', 'Economics', 'Business Studies', 'Accounting',
            'Computer Applications Technology', 'Information Technology',
            'Agricultural Sciences', 'Consumer Studies', 'Hospitality Studies',
            'Tourism', 'Dramatic Arts', 'Music', 'Visual Arts', 'Engineering Graphics',
            'Religion Studies', 'Philosophy'
        ]
        
        title_upper = title.upper()
        for subject in subjects:
            if subject.upper() in title_upper:
                return subject
        
        # Default fallback
        return 'General Studies'
    
    def list_downloaded_files(self):
        """List all downloaded PDF files"""
        if os.path.exists(self.upload_dir):
            files = os.listdir(self.upload_dir)
            pdf_files = [f for f in files if f.endswith('.pdf')]
            return pdf_files
        return []


def scrape_2011_feb_march_papers():
    """Main function to scrape 2011 February/March papers"""
    url = "https://www.education.gov.za/Curriculum/NationalSeniorCertificate(NSC)Examinations/NSC2011FebruaryMarchExaminationpapers.aspx"
    
    scraper = SpecificURLScraper()
    result = scraper.scrape_specific_url(url)
    
    if result:
        print(f"✅ Successfully scraped and downloaded {len(result)} PDFs")
        print(f"📁 Files saved to: {scraper.upload_dir}")
        
        print("\n📋 Downloaded files:")
        for file_info in result:
            print(f"  - {file_info['filename']}")
            print(f"    Title: {file_info['title']}")
            print(f"    URL: {file_info['url']}")
            print()
        
        return True
    else:
        print("❌ Scraping failed")
        return False
