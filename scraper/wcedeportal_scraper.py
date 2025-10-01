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

class WCEDePortalScraper:
    """Scraper for wcedeportal.co.za"""
    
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
    
    def scrape_wcedeportal(self):
        """Scrape papers from wcedeportal.co.za"""
        logger.info("Starting WCED ePortal scraper...")
        
        # Create scraping job
        job = ScrapingJob.objects.create(
            source='WCED_EPORTAL',
            url='https://wcedeportal.co.za/',
            status='RUNNING'
        )
        
        try:
            # Main portal URL
            main_url = 'https://wcedeportal.co.za/'
            response = self.make_request(main_url)
            if not response:
                job.status = 'FAILED'
                job.error_message = "Failed to fetch main page"
                job.save()
                return []
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Look for examination papers links
            exam_links = soup.find_all('a', href=re.compile(r'exam|paper|nsc', re.I))
            logger.info(f"Found {len(exam_links)} potential exam links")
            
            downloaded_files = []
            
            for link in exam_links:
                try:
                    href = link.get('href')
                    text = link.get_text(strip=True)
                    
                    if not href or not text:
                        continue
                    
                    # Skip non-relevant links
                    if any(skip in text.lower() for skip in ['home', 'about', 'contact', 'login', 'register']):
                        continue
                    
                    # Make full URL
                    if href.startswith('/'):
                        full_url = urljoin(main_url, href)
                    elif href.startswith('http'):
                        full_url = href
                    else:
                        continue
                    
                    logger.info(f"Checking link: {text} -> {full_url}")
                    
                    # Try to scrape this page
                    page_files = self.scrape_page(full_url, text, job)
                    downloaded_files.extend(page_files)
                    
                    # Delay between pages
                    time.sleep(2)
                    
                except Exception as e:
                    logger.error(f"Error processing link {link}: {e}")
                    continue
            
            job.status = 'COMPLETED'
            job.completed_at = timezone.now()
            job.papers_scraped = len(downloaded_files)
            job.save()
            
            logger.info(f"WCED ePortal scraping completed. Downloaded {len(downloaded_files)} PDFs")
            return downloaded_files
            
        except Exception as e:
            logger.error(f"Error during WCED ePortal scraping: {e}")
            job.status = 'FAILED'
            job.error_message = str(e)
            job.completed_at = timezone.now()
            job.save()
            return []
    
    def scrape_page(self, url, page_title, job):
        """Scrape a specific page for PDFs"""
        try:
            response = self.make_request(url)
            if not response:
                return []
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Look for PDF links
            pdf_links = soup.find_all('a', href=re.compile(r'\.pdf$', re.I))
            
            downloaded_files = []
            file_counter = 1
            
            for pdf_link in pdf_links:
                try:
                    pdf_url = urljoin(url, pdf_link['href'])
                    pdf_title = pdf_link.get_text(strip=True)
                    
                    if not pdf_title:
                        pdf_title = f"Paper {file_counter}"
                    
                    # Clean filename
                    safe_filename = re.sub(r'[^\w\s-]', '', pdf_title)
                    safe_filename = re.sub(r'[-\s]+', '-', safe_filename)
                    filename = f"WCED_{file_counter:03d}_{safe_filename}.pdf"
                    
                    logger.info(f"Processing: {pdf_title} -> {filename}")
                    
                    # Download PDF
                    file_path = self.download_pdf(pdf_url, filename)
                    if file_path:
                        downloaded_files.append({
                            'url': pdf_url,
                            'title': pdf_title,
                            'filename': filename,
                            'file_path': file_path
                        })
                        
                        # Create scraped paper record
                        subject_name = self.extract_subject_from_title(pdf_title)
                        subject, created = Subject.objects.get_or_create(
                            name=subject_name,
                            defaults={'code': subject_name.upper()[:10]}
                        )
                        
                        # Try to extract year from title or URL
                        year = self.extract_year_from_title(pdf_title, url)
                        
                        scraped_paper = ScrapedPaper.objects.create(
                            job=job,
                            title=pdf_title,
                            year=year,
                            subject=subject,
                            exam_type='NSC',
                            exam_period='NOVEMBER',  # Default
                            paper_url=pdf_url,
                            file_size=os.path.getsize(file_path) if os.path.exists(file_path) else 0
                        )
                        
                        logger.info(f"Created scraped paper: {subject_name} {year} - {pdf_title}")
                        
                        # Convert to QuestionPaper
                        question_paper = QuestionPaper.objects.create(
                            title=pdf_title,
                            subject=subject,
                            year=year,
                            exam_type='NSC',
                            exam_period='NOVEMBER',
                            source_url=pdf_url,
                            source_name='wcedeportal.co.za',
                            is_scraped=True,
                            is_approved=True
                        )
                        
                        logger.info(f"Created question paper: {question_paper.title}")
                        
                        file_counter += 1
                    
                    # Small delay between downloads
                    time.sleep(1)
                    
                except Exception as e:
                    logger.error(f"Error processing PDF link {pdf_link}: {e}")
                    continue
            
            return downloaded_files
            
        except Exception as e:
            logger.error(f"Error scraping page {url}: {e}")
            return []
    
    def extract_subject_from_title(self, title):
        """Extract subject name from PDF title"""
        subjects = [
            'Mathematics', 'English', 'Afrikaans', 'Physical Sciences', 'Life Sciences',
            'History', 'Geography', 'Economics', 'Business Studies', 'Accounting',
            'Computer Applications Technology', 'Information Technology',
            'Agricultural Sciences', 'Consumer Studies', 'Hospitality Studies',
            'Tourism', 'Dramatic Arts', 'Music', 'Visual Arts', 'Engineering Graphics',
            'Religion Studies', 'Philosophy', 'IsiZulu', 'IsiXhosa', 'Sesotho',
            'Setswana', 'Sepedi', 'Siswati', 'Tshivenda', 'Xitsonga', 'IsiNdebele'
        ]
        
        title_upper = title.upper()
        for subject in subjects:
            if subject.upper() in title_upper:
                return subject
        
        return 'General Studies'
    
    def extract_year_from_title(self, title, url):
        """Extract year from title or URL"""
        # Look for 4-digit year in title
        year_match = re.search(r'\b(20\d{2})\b', title)
        if year_match:
            return int(year_match.group(1))
        
        # Look for 4-digit year in URL
        year_match = re.search(r'\b(20\d{2})\b', url)
        if year_match:
            return int(year_match.group(1))
        
        # Default to current year
        return 2024


def scrape_wcedeportal_papers():
    """Main function to scrape WCED ePortal papers"""
    scraper = WCEDePortalScraper()
    result = scraper.scrape_wcedeportal()
    
    if result:
        print(f"✅ Successfully scraped and downloaded {len(result)} PDFs from WCED ePortal")
        print(f"📁 Files saved to: {scraper.upload_dir}")
        
        print("\n📋 Downloaded files:")
        for file_info in result:
            print(f"  - {file_info['filename']}")
            print(f"    Title: {file_info['title']}")
            print(f"    URL: {file_info['url']}")
            print()
        
        return True
    else:
        print("❌ WCED ePortal scraping failed")
        return False
