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

class AdditionalSourcesScraper:
    """Scraper for additional South African education sources"""
    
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
    
    def scrape_dbe_gov_za(self):
        """Scrape from dbe.gov.za (Department of Basic Education)"""
        logger.info("Starting DBE.gov.za scraper...")
        
        job = ScrapingJob.objects.create(
            source='DBE_GOV_ZA',
            url='https://www.dbe.gov.za/',
            status='RUNNING'
        )
        
        try:
            # Try different DBE URLs
            urls_to_try = [
                'https://www.dbe.gov.za/Examinations/NationalSeniorCertificate(NSC)Examinations.aspx',
                'https://www.dbe.gov.za/Curriculum/NationalSeniorCertificate(NSC)Examinations.aspx',
                'https://www.dbe.gov.za/Curriculum/Examinations.aspx'
            ]
            
            downloaded_files = []
            
            for url in urls_to_try:
                try:
                    response = self.make_request(url)
                    if not response:
                        continue
                    
                    soup = BeautifulSoup(response.content, 'html.parser')
                    
                    # Look for PDF links
                    pdf_links = soup.find_all('a', href=re.compile(r'\.pdf$', re.I))
                    
                    file_counter = 1
                    for pdf_link in pdf_links:
                        try:
                            pdf_url = urljoin(url, pdf_link['href'])
                            pdf_title = pdf_link.get_text(strip=True)
                            
                            if not pdf_title:
                                pdf_title = f"DBE Paper {file_counter}"
                            
                            # Clean filename
                            safe_filename = re.sub(r'[^\w\s-]', '', pdf_title)
                            safe_filename = re.sub(r'[-\s]+', '-', safe_filename)
                            filename = f"DBE_{file_counter:03d}_{safe_filename}.pdf"
                            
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
                                
                                # Create database records
                                self.create_database_records(pdf_title, pdf_url, file_path, job)
                                
                                file_counter += 1
                            
                            time.sleep(1)
                            
                        except Exception as e:
                            logger.error(f"Error processing PDF link {pdf_link}: {e}")
                            continue
                    
                    time.sleep(2)
                    
                except Exception as e:
                    logger.error(f"Error processing URL {url}: {e}")
                    continue
            
            job.status = 'COMPLETED'
            job.completed_at = timezone.now()
            job.papers_scraped = len(downloaded_files)
            job.save()
            
            logger.info(f"DBE.gov.za scraping completed. Downloaded {len(downloaded_files)} PDFs")
            return downloaded_files
            
        except Exception as e:
            logger.error(f"Error during DBE.gov.za scraping: {e}")
            job.status = 'FAILED'
            job.error_message = str(e)
            job.completed_at = timezone.now()
            job.save()
            return []
    
    def scrape_sace_org_za(self):
        """Scrape from sace.org.za (South African Council for Educators)"""
        logger.info("Starting SACE.org.za scraper...")
        
        job = ScrapingJob.objects.create(
            source='SACE_ORG_ZA',
            url='https://www.sace.org.za/',
            status='RUNNING'
        )
        
        try:
            # SACE might have some educational resources
            main_url = 'https://www.sace.org.za/'
            response = self.make_request(main_url)
            if not response:
                job.status = 'FAILED'
                job.error_message = "Failed to fetch main page"
                job.save()
                return []
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Look for examination or curriculum links
            exam_links = soup.find_all('a', href=re.compile(r'exam|curriculum|nsc|paper', re.I))
            
            downloaded_files = []
            file_counter = 1
            
            for link in exam_links:
                try:
                    href = link.get('href')
                    text = link.get_text(strip=True)
                    
                    if not href or not text:
                        continue
                    
                    # Make full URL
                    if href.startswith('/'):
                        full_url = urljoin(main_url, href)
                    elif href.startswith('http'):
                        full_url = href
                    else:
                        continue
                    
                    # Try to scrape this page for PDFs
                    page_files = self.scrape_page_for_pdfs(full_url, text, job, file_counter)
                    downloaded_files.extend(page_files)
                    file_counter += len(page_files)
                    
                    time.sleep(2)
                    
                except Exception as e:
                    logger.error(f"Error processing link {link}: {e}")
                    continue
            
            job.status = 'COMPLETED'
            job.completed_at = timezone.now()
            job.papers_scraped = len(downloaded_files)
            job.save()
            
            logger.info(f"SACE.org.za scraping completed. Downloaded {len(downloaded_files)} PDFs")
            return downloaded_files
            
        except Exception as e:
            logger.error(f"Error during SACE.org.za scraping: {e}")
            job.status = 'FAILED'
            job.error_message = str(e)
            job.completed_at = timezone.now()
            job.save()
            return []
    
    def scrape_page_for_pdfs(self, url, page_title, job, start_counter):
        """Scrape a specific page for PDFs"""
        try:
            response = self.make_request(url)
            if not response:
                return []
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Look for PDF links
            pdf_links = soup.find_all('a', href=re.compile(r'\.pdf$', re.I))
            
            downloaded_files = []
            file_counter = start_counter
            
            for pdf_link in pdf_links:
                try:
                    pdf_url = urljoin(url, pdf_link['href'])
                    pdf_title = pdf_link.get_text(strip=True)
                    
                    if not pdf_title:
                        pdf_title = f"Paper {file_counter}"
                    
                    # Clean filename
                    safe_filename = re.sub(r'[^\w\s-]', '', pdf_title)
                    safe_filename = re.sub(r'[-\s]+', '-', safe_filename)
                    filename = f"ADDITIONAL_{file_counter:03d}_{safe_filename}.pdf"
                    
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
                        
                        # Create database records
                        self.create_database_records(pdf_title, pdf_url, file_path, job)
                        
                        file_counter += 1
                    
                    time.sleep(1)
                    
                except Exception as e:
                    logger.error(f"Error processing PDF link {pdf_link}: {e}")
                    continue
            
            return downloaded_files
            
        except Exception as e:
            logger.error(f"Error scraping page {url}: {e}")
            return []
    
    def create_database_records(self, title, url, file_path, job):
        """Create database records for scraped paper"""
        try:
            # Extract subject and year
            subject_name = self.extract_subject_from_title(title)
            year = self.extract_year_from_title(title)
            
            # Create subject if doesn't exist
            subject, created = Subject.objects.get_or_create(
                name=subject_name,
                defaults={'code': subject_name.upper()[:10]}
            )
            
            # Create scraped paper record
            scraped_paper = ScrapedPaper.objects.create(
                job=job,
                title=title,
                year=year,
                subject=subject,
                exam_type='NSC',
                exam_period='NOVEMBER',
                paper_url=url,
                file_size=os.path.getsize(file_path) if os.path.exists(file_path) else 0
            )
            
            # Create question paper record
            question_paper = QuestionPaper.objects.create(
                title=title,
                subject=subject,
                year=year,
                exam_type='NSC',
                exam_period='NOVEMBER',
                source_url=url,
                source_name=job.source,
                is_scraped=True,
                is_approved=True
            )
            
            logger.info(f"Created records for: {subject_name} {year} - {title}")
            
        except Exception as e:
            logger.error(f"Error creating database records for {title}: {e}")
    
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
    
    def extract_year_from_title(self, title):
        """Extract year from title or URL"""
        # Look for 4-digit year in title
        year_match = re.search(r'\b(20\d{2})\b', title)
        if year_match:
            return int(year_match.group(1))
        
        # Default to current year
        return 2024


def scrape_additional_sources():
    """Main function to scrape additional sources"""
    scraper = AdditionalSourcesScraper()
    
    all_downloaded_files = []
    
    # Try DBE.gov.za
    try:
        dbe_files = scraper.scrape_dbe_gov_za()
        all_downloaded_files.extend(dbe_files)
    except Exception as e:
        logger.error(f"Error scraping DBE.gov.za: {e}")
    
    # Try SACE.org.za
    try:
        sace_files = scraper.scrape_sace_org_za()
        all_downloaded_files.extend(sace_files)
    except Exception as e:
        logger.error(f"Error scraping SACE.org.za: {e}")
    
    if all_downloaded_files:
        print(f"✅ Successfully scraped and downloaded {len(all_downloaded_files)} PDFs from additional sources")
        print(f"📁 Files saved to: {scraper.upload_dir}")
        
        print("\n📋 Downloaded files:")
        for file_info in all_downloaded_files:
            print(f"  - {file_info['filename']}")
            print(f"    Title: {file_info['title']}")
            print(f"    URL: {file_info['url']}")
            print()
        
        return True
    else:
        print("❌ Additional sources scraping failed")
        return False
