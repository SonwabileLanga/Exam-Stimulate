from django.core.management.base import BaseCommand
from scraper.specific_scraper import scrape_2011_feb_march_papers
import os

class Command(BaseCommand):
    help = 'Scrape 2011 February/March examination papers from education.gov.za'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("Starting 2011 February/March papers scraper..."))
        
        # Create the upload directory
        upload_dir = '/home/sonwabile/Desktop/Django/scraped_pdfs'
        os.makedirs(upload_dir, exist_ok=True)
        self.stdout.write(f"Upload directory: {upload_dir}")
        
        # Run the scraper
        success = scrape_2011_feb_march_papers()
        
        if success:
            self.stdout.write(self.style.SUCCESS("✅ Scraping completed successfully!"))
            
            # List downloaded files
            if os.path.exists(upload_dir):
                files = [f for f in os.listdir(upload_dir) if f.endswith('.pdf')]
                self.stdout.write(f"📁 Downloaded {len(files)} PDF files:")
                for file in files:
                    file_path = os.path.join(upload_dir, file)
                    file_size = os.path.getsize(file_path)
                    self.stdout.write(f"  - {file} ({file_size:,} bytes)")
        else:
            self.stdout.write(self.style.ERROR("❌ Scraping failed!"))
