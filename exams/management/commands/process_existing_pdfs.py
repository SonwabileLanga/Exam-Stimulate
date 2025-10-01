from django.core.management.base import BaseCommand
from exams.models import Subject, QuestionPaper
import os
import re

class Command(BaseCommand):
    help = 'Process existing PDF files and add them to the database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be processed without actually creating records'
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("🔄 Processing existing PDF files..."))
        
        pdf_dir = '/home/sonwabile/Desktop/Django/scraped_pdfs'
        
        if not os.path.exists(pdf_dir):
            self.stdout.write(self.style.ERROR("❌ PDF directory not found!"))
            return
        
        # Get all PDF files
        pdf_files = [f for f in os.listdir(pdf_dir) if f.endswith('.pdf')]
        self.stdout.write(f"📁 Found {len(pdf_files)} PDF files")
        
        # Group by year
        by_year = {}
        for file in pdf_files:
            if file.startswith('20'):
                year = int(file[:4])
                if year not in by_year:
                    by_year[year] = []
                by_year[year].append(file)
        
        self.stdout.write("\n📊 Files by year:")
        for year in sorted(by_year.keys()):
            self.stdout.write(f"  {year}: {len(by_year[year])} files")
        
        # Process files
        processed_count = 0
        skipped_count = 0
        
        for year in sorted(by_year.keys()):
            self.stdout.write(f"\n🔄 Processing {year} files...")
            
            for file in by_year[year]:
                try:
                    # Extract information from filename
                    file_info = self.parse_filename(file)
                    
                    if not file_info:
                        skipped_count += 1
                        continue
                    
                    # Check if already exists
                    existing = QuestionPaper.objects.filter(
                        title__icontains=file_info['title'],
                        year=year,
                        subject__name=file_info['subject']
                    ).first()
                    
                    if existing:
                        skipped_count += 1
                        continue
                    
                    if options['dry_run']:
                        self.stdout.write(f"  Would create: {file_info['subject']} {year} - {file_info['title']}")
                        processed_count += 1
                    else:
                        # Create subject if doesn't exist
                        subject, created = Subject.objects.get_or_create(
                            name=file_info['subject'],
                            defaults={'code': file_info['subject'].upper()[:10]}
                        )
                        
                        # Create question paper
                        question_paper = QuestionPaper.objects.create(
                            title=file_info['title'],
                            subject=subject,
                            year=year,
                            exam_type=file_info['exam_type'],
                            exam_period=file_info['exam_period'],
                            source_name='education.gov.za',
                            is_scraped=True,
                            is_approved=True
                        )
                        
                        self.stdout.write(f"  ✅ Created: {file_info['subject']} {year} - {file_info['title']}")
                        processed_count += 1
                
                except Exception as e:
                    self.stdout.write(f"  ❌ Error processing {file}: {e}")
                    skipped_count += 1
                    continue
        
        if options['dry_run']:
            self.stdout.write(f"\n📊 Dry run results:")
            self.stdout.write(f"  Would process: {processed_count} files")
            self.stdout.write(f"  Would skip: {skipped_count} files")
        else:
            self.stdout.write(f"\n✅ Processing completed!")
            self.stdout.write(f"  Processed: {processed_count} files")
            self.stdout.write(f"  Skipped: {skipped_count} files")
            
            # Show final database status
            total_papers = QuestionPaper.objects.count()
            approved_papers = QuestionPaper.objects.filter(is_approved=True).count()
            self.stdout.write(f"\n📊 Database status:")
            self.stdout.write(f"  Total papers: {total_papers}")
            self.stdout.write(f"  Approved papers: {approved_papers}")

    def parse_filename(self, filename):
        """Parse filename to extract information"""
        try:
            # Remove .pdf extension
            name = filename.replace('.pdf', '')
            
            # Extract year (first 4 digits)
            year_match = re.search(r'^(\d{4})', name)
            if not year_match:
                return None
            
            year = int(year_match.group(1))
            
            # Extract exam type and period
            exam_type = 'NSC'
            exam_period = 'NOVEMBER'
            
            if 'feb_march' in name.lower():
                exam_period = 'FEB_MARCH'
            elif 'november' in name.lower():
                exam_period = 'NOVEMBER'
            elif 'exemplar' in name.lower():
                exam_type = 'EXEMPLAR'
            
            # Extract subject and title
            # Remove year and exam type from name
            clean_name = re.sub(r'^\d{4}_(feb_march|november|exemplars)_\d+_', '', name)
            clean_name = clean_name.replace('_', ' ')
            
            # Try to extract subject
            subjects = [
                'Mathematics', 'English', 'Afrikaans', 'Physical Sciences', 'Life Sciences',
                'History', 'Geography', 'Economics', 'Business Studies', 'Accounting',
                'Computer Applications Technology', 'Information Technology',
                'Agricultural Sciences', 'Consumer Studies', 'Hospitality Studies',
                'Tourism', 'Dramatic Arts', 'Music', 'Visual Arts', 'Engineering Graphics',
                'Religion Studies', 'Philosophy', 'IsiZulu', 'IsiXhosa', 'Sesotho',
                'Setswana', 'Sepedi', 'Siswati', 'Tshivenda', 'Xitsonga', 'IsiNdebele'
            ]
            
            subject = 'General Studies'
            for subj in subjects:
                if subj.lower() in clean_name.lower():
                    subject = subj
                    break
            
            return {
                'year': year,
                'subject': subject,
                'title': clean_name,
                'exam_type': exam_type,
                'exam_period': exam_period
            }
            
        except Exception as e:
            return None
