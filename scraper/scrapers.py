import requests
from bs4 import BeautifulSoup
import re
from urllib.parse import urljoin, urlparse
from django.utils import timezone
from .models import ScrapingJob, ScrapedPaper
from exams.models import Subject, QuestionPaper
import logging
import time
import random

logger = logging.getLogger(__name__)


class BaseScraper:
    """Base class for all scrapers"""
    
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
    
    def scrape(self, job):
        """Main scraping method to be implemented by subclasses"""
        raise NotImplementedError
    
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


class EducationGovZaScraper(BaseScraper):
    """Scraper for education.gov.za past papers"""
    
    def __init__(self):
        super().__init__()
        self.base_url = "https://www.education.gov.za"
        self.past_papers_url = "https://www.education.gov.za/Curriculum/NationalSeniorCertificate(NSC)Examinations/NSCPastExaminationpapers.aspx"
    
    def scrape(self, job):
        """Scrape past papers from education.gov.za"""
        try:
            job.status = 'RUNNING'
            job.save()
            
            # Get the main past papers page with retry logic
            response = self.make_request(self.past_papers_url)
            if not response:
                raise Exception("Failed to fetch main page after all retries")
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Find all past paper links
            paper_links = self._extract_paper_links(soup)
            logger.info(f"Found {len(paper_links)} paper links")
            
            papers_scraped = 0
            for i, link_data in enumerate(paper_links):
                try:
                    # Add delay between requests to be respectful
                    if i > 0:
                        time.sleep(random.uniform(1, 3))
                    
                    self._process_paper_link(link_data, job)
                    papers_scraped += 1
                    logger.info(f"Successfully processed paper {i+1}/{len(paper_links)}: {link_data.get('title', 'Unknown')}")
                    
                except Exception as e:
                    logger.error(f"Error processing paper {link_data.get('title', 'Unknown')}: {str(e)}")
                    continue
            
            job.status = 'COMPLETED'
            job.completed_at = timezone.now()
            job.papers_scraped = papers_scraped
            job.save()
            logger.info(f"Scraping completed. Processed {papers_scraped} papers.")
            
        except Exception as e:
            job.status = 'FAILED'
            job.error_message = str(e)
            job.completed_at = timezone.now()
            job.save()
            logger.error(f"Scraping job failed: {str(e)}")
    
    def _extract_paper_links(self, soup):
        """Extract paper links from the main page"""
        links = []
        
        # Find the table with past papers
        table = soup.find('table')
        if not table:
            return links
        
        rows = table.find_all('tr')
        for row in rows[1:]:  # Skip header row
            cells = row.find_all('td')
            if len(cells) >= 1:
                link_cell = cells[0]
                link = link_cell.find('a')
                if link:
                    title = link.get_text(strip=True)
                    href = link.get('href')
                    if href:
                        full_url = urljoin(self.base_url, href)
                        year = self._extract_year_from_title(title)
                        links.append({
                            'title': title,
                            'url': full_url,
                            'year': year
                        })
        
        return links
    
    def _extract_year_from_title(self, title):
        """Extract year from paper title"""
        year_match = re.search(r'20\d{2}', title)
        return int(year_match.group()) if year_match else None
    
    def _process_paper_link(self, link_data, job):
        """Process individual paper link"""
        try:
            response = self.make_request(link_data['url'])
            if not response:
                logger.warning(f"Failed to fetch paper page: {link_data['url']}")
                return
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Look for PDF links
            pdf_links = soup.find_all('a', href=re.compile(r'\.pdf$', re.I))
            logger.info(f"Found {len(pdf_links)} PDF links on {link_data['url']}")
            
            if pdf_links:
                for pdf_link in pdf_links:
                    pdf_url = urljoin(link_data['url'], pdf_link['href'])
                    pdf_title = pdf_link.get_text(strip=True)
                    
                    # Determine subject and exam details from title
                    subject, exam_type, exam_period = self._parse_paper_title(pdf_title)
                    
                    if subject and link_data['year']:
                        # Create scraped paper record
                        scraped_paper = ScrapedPaper.objects.create(
                            job=job,
                            title=pdf_title,
                            year=link_data['year'],
                            subject=subject,
                            exam_type=exam_type,
                            exam_period=exam_period,
                            paper_url=pdf_url,
                            file_size=0  # We'll get this later if needed
                        )
                        logger.info(f"Created scraped paper: {subject} {link_data['year']} - {pdf_title}")
                        
                        # Try to find corresponding memo
                        memo_url = self._find_memo_url(soup, pdf_title)
                        if memo_url:
                            scraped_paper.memo_url = memo_url
                            scraped_paper.save()
            else:
                # No PDF links found, create a general record for this year/subject combination
                # Extract subject from the page title or content
                page_title = soup.find('title')
                if page_title:
                    page_title_text = page_title.get_text(strip=True)
                    subject, exam_type, exam_period = self._parse_paper_title(page_title_text)
                    
                    if subject and link_data['year']:
                        scraped_paper = ScrapedPaper.objects.create(
                            job=job,
                            title=link_data['title'],
                            year=link_data['year'],
                            subject=subject,
                            exam_type=exam_type,
                            exam_period=exam_period,
                            paper_url=link_data['url'],
                            file_size=0
                        )
                        logger.info(f"Created general scraped paper: {subject} {link_data['year']} - {link_data['title']}")
        
        except Exception as e:
            logger.error(f"Error processing paper link {link_data['url']}: {str(e)}")
    
    def _parse_paper_title(self, title):
        """Parse paper title to extract subject, exam type, and period"""
        subject = None
        exam_type = 'NSC'
        exam_period = 'NOVEMBER'
        
        # Common subjects mapping
        subject_mapping = {
            'mathematics': 'Mathematics',
            'maths': 'Mathematics',
            'physical sciences': 'Physical Sciences',
            'physics': 'Physical Sciences',
            'chemistry': 'Physical Sciences',
            'life sciences': 'Life Sciences',
            'biology': 'Life Sciences',
            'english': 'English',
            'afrikaans': 'Afrikaans',
            'history': 'History',
            'geography': 'Geography',
            'economics': 'Economics',
            'accounting': 'Accounting',
            'business studies': 'Business Studies',
            'computer applications technology': 'Computer Applications Technology',
            'cat': 'Computer Applications Technology',
        }
        
        title_lower = title.lower()
        
        # Extract subject
        for key, value in subject_mapping.items():
            if key in title_lower:
                subject = value
                break
        
        # Extract exam period
        if 'may' in title_lower or 'june' in title_lower:
            exam_period = 'MAY_JUNE'
        elif 'feb' in title_lower or 'march' in title_lower:
            exam_period = 'FEB_MARCH'
        elif 'september' in title_lower:
            exam_period = 'SEPTEMBER'
        
        # Extract exam type
        if 'exemplar' in title_lower:
            exam_type = 'EXEMPLAR'
        elif 'common' in title_lower:
            exam_type = 'COMMON'
        elif 'sc' in title_lower and 'nsc' not in title_lower:
            exam_type = 'SC'
        
        return subject, exam_type, exam_period
    
    def _find_memo_url(self, soup, paper_title):
        """Find corresponding memo URL for a paper"""
        # Look for memo links near the paper link
        memo_links = soup.find_all('a', href=re.compile(r'\.pdf$', re.I))
        
        for link in memo_links:
            link_text = link.get_text(strip=True).lower()
            if 'memo' in link_text or 'answer' in link_text:
                return urljoin(self.base_url, link['href'])
        
        return None


class WCEDePortalScraper(BaseScraper):
    """Scraper for wcedeportal.co.za past papers"""
    
    def __init__(self):
        super().__init__()
        self.base_url = "https://www.wcedeportal.co.za"
        self.past_papers_url = "https://www.wcedeportal.co.za/past-papers"
    
    def scrape(self, job):
        """Scrape past papers from wcedeportal.co.za"""
        try:
            job.status = 'RUNNING'
            job.save()
            
            # Get the main past papers page
            response = self.session.get(self.past_papers_url)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Find all subject sections
            subject_sections = self._extract_subject_sections(soup)
            
            papers_scraped = 0
            for section in subject_sections:
                try:
                    papers = self._process_subject_section(section, job)
                    papers_scraped += papers
                except Exception as e:
                    logger.error(f"Error processing subject section: {str(e)}")
                    continue
            
            job.status = 'COMPLETED'
            job.completed_at = timezone.now()
            job.papers_scraped = papers_scraped
            job.save()
            
        except Exception as e:
            job.status = 'FAILED'
            job.error_message = str(e)
            job.completed_at = timezone.now()
            job.save()
            logger.error(f"Scraping job failed: {str(e)}")
    
    def _extract_subject_sections(self, soup):
        """Extract subject sections from the page"""
        sections = []
        
        # Look for subject headings and their content
        headings = soup.find_all(['h2', 'h3', 'h4'], string=re.compile(r'[A-Za-z\s]+'))
        
        for heading in headings:
            section = {
                'subject': heading.get_text(strip=True),
                'content': heading.find_next_sibling()
            }
            sections.append(section)
        
        return sections
    
    def _process_subject_section(self, section, job):
        """Process a subject section to extract papers"""
        papers_count = 0
        
        if not section['content']:
            return papers_count
        
        # Look for paper links in the section
        links = section['content'].find_all('a', href=re.compile(r'\.pdf$', re.I))
        
        for link in links:
            try:
                paper_url = urljoin(self.base_url, link['href'])
                paper_title = link.get_text(strip=True)
                
                # Extract year and exam details
                year = self._extract_year_from_title(paper_title)
                exam_type, exam_period = self._parse_exam_details(paper_title)
                
                if year:
                    scraped_paper = ScrapedPaper.objects.create(
                        job=job,
                        title=paper_title,
                        year=year,
                        subject=section['subject'],
                        exam_type=exam_type,
                        exam_period=exam_period,
                        paper_url=paper_url,
                        file_size=0
                    )
                    papers_count += 1
                    
            except Exception as e:
                logger.error(f"Error processing paper {paper_title}: {str(e)}")
                continue
        
        return papers_count
    
    def _extract_year_from_title(self, title):
        """Extract year from paper title"""
        year_match = re.search(r'20\d{2}', title)
        return int(year_match.group()) if year_match else None
    
    def _parse_exam_details(self, title):
        """Parse exam type and period from title"""
        title_lower = title.lower()
        
        exam_type = 'NSC'
        exam_period = 'NOVEMBER'
        
        if 'may' in title_lower or 'june' in title_lower:
            exam_period = 'MAY_JUNE'
        elif 'feb' in title_lower or 'march' in title_lower:
            exam_period = 'FEB_MARCH'
        elif 'september' in title_lower:
            exam_period = 'SEPTEMBER'
        
        if 'exemplar' in title_lower:
            exam_type = 'EXEMPLAR'
        elif 'common' in title_lower:
            exam_type = 'COMMON'
        
        return exam_type, exam_period


class ScraperService:
    """Service class to manage scraping operations"""
    
    @staticmethod
    def start_scraping_job(source, url, search_term=None):
        """Start a new scraping job"""
        job = ScrapingJob.objects.create(
            source=source,
            url=url,
            search_term=search_term
        )
        
        # Start scraping in background (you might want to use Celery for this)
        if source == 'EDUCATION_GOV_ZA':
            scraper = EducationGovZaScraper()
        elif source == 'WCED_EPORTAL':
            scraper = WCEDePortalScraper()
        else:
            raise ValueError(f"Unknown source: {source}")
        
        scraper.scrape(job)
        return job
    
    @staticmethod
    def process_scraped_papers():
        """Process scraped papers and create QuestionPaper objects"""
        unprocessed_papers = ScrapedPaper.objects.filter(is_processed=False)
        
        for paper in unprocessed_papers:
            try:
                # Get or create subject
                subject, created = Subject.objects.get_or_create(
                    name=paper.subject,
                    defaults={'code': paper.subject[:3].upper()}
                )
                
                # Create question paper
                question_paper = QuestionPaper.objects.create(
                    title=paper.title,
                    subject=subject,
                    year=paper.year,
                    exam_type=paper.exam_type,
                    exam_period=paper.exam_period,
                    source_url=paper.paper_url,
                    source_name=paper.job.get_source_display(),
                    is_scraped=True
                )
                
                paper.is_processed = True
                paper.save()
                
            except Exception as e:
                logger.error(f"Error processing scraped paper {paper.id}: {str(e)}")
                continue
