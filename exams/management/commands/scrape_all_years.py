from django.core.management.base import BaseCommand
from scraper.multi_year_scraper import scrape_all_years_2011_2024
import os

class Command(BaseCommand):
    help = 'Scrape all examination papers and memos from 2011 to 2024'

    def add_arguments(self, parser):
        parser.add_argument(
            '--start-year',
            type=int,
            default=2011,
            help='Starting year for scraping (default: 2011)'
        )
        parser.add_argument(
            '--end-year',
            type=int,
            default=2024,
            help='Ending year for scraping (default: 2024)'
        )
        parser.add_argument(
            '--years-only',
            nargs='+',
            type=int,
            help='Specific years to scrape (e.g., --years-only 2020 2021 2022)'
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("🚀 Starting comprehensive multi-year scraper..."))
        
        # Create the upload directory
        upload_dir = '/home/sonwabile/Desktop/Django/scraped_pdfs'
        os.makedirs(upload_dir, exist_ok=True)
        self.stdout.write(f"📁 Upload directory: {upload_dir}")
        
        # Show what will be scraped
        if options['years_only']:
            years = options['years_only']
            self.stdout.write(f"📅 Scraping specific years: {', '.join(map(str, years))}")
        else:
            start_year = options['start_year']
            end_year = options['end_year']
            years = list(range(start_year, end_year + 1))
            self.stdout.write(f"📅 Scraping years: {start_year} to {end_year}")
        
        self.stdout.write("🌐 Sources: education.gov.za")
        self.stdout.write("📚 Exam types: February/March, November, Exemplars")
        self.stdout.write("📄 File types: Question papers and memos")
        
        # Run the scraper
        success = scrape_all_years_2011_2024()
        
        if success:
            self.stdout.write(self.style.SUCCESS("✅ Multi-year scraping completed successfully!"))
            
            # List downloaded files by year
            if os.path.exists(upload_dir):
                files = [f for f in os.listdir(upload_dir) if f.endswith('.pdf')]
                self.stdout.write(f"📁 Total PDF files: {len(files)}")
                
                # Group by year
                by_year = {}
                for file in files:
                    if file.startswith('20'):  # Files starting with year
                        year = int(file[:4])
                        if year not in by_year:
                            by_year[year] = []
                        by_year[year].append(file)
                
                self.stdout.write("\n📊 Files by year:")
                for year in sorted(by_year.keys()):
                    count = len(by_year[year])
                    total_size = sum(os.path.getsize(os.path.join(upload_dir, f)) for f in by_year[year])
                    size_mb = total_size / (1024 * 1024)
                    self.stdout.write(f"  {year}: {count} files ({size_mb:.1f} MB)")
                
                # Show recent files
                recent_files = sorted(files, key=lambda x: os.path.getmtime(os.path.join(upload_dir, x)), reverse=True)[:10]
                self.stdout.write(f"\n📄 Recent files:")
                for file in recent_files:
                    file_path = os.path.join(upload_dir, file)
                    size = os.path.getsize(file_path)
                    size_kb = size / 1024
                    self.stdout.write(f"  - {file} ({size_kb:.1f} KB)")
        else:
            self.stdout.write(self.style.ERROR("❌ Multi-year scraping failed!"))
