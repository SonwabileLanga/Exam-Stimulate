from django.core.management.base import BaseCommand
from scraper.additional_sources_scraper import scrape_additional_sources
import os

class Command(BaseCommand):
    help = 'Scrape examination papers from additional South African education sources'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("🚀 Starting additional sources scraper..."))
        
        # Create the upload directory
        upload_dir = '/home/sonwabile/Desktop/Django/scraped_pdfs'
        os.makedirs(upload_dir, exist_ok=True)
        self.stdout.write(f"📁 Upload directory: {upload_dir}")
        
        self.stdout.write("🌐 Sources: DBE.gov.za, SACE.org.za")
        self.stdout.write("📚 Content: Additional examination papers and resources")
        
        # Run the scraper
        success = scrape_additional_sources()
        
        if success:
            self.stdout.write(self.style.SUCCESS("✅ Additional sources scraping completed successfully!"))
            
            # List downloaded files
            if os.path.exists(upload_dir):
                files = [f for f in os.listdir(upload_dir) if f.endswith('.pdf')]
                additional_files = [f for f in files if f.startswith(('DBE_', 'ADDITIONAL_'))]
                self.stdout.write(f"📁 Total PDF files: {len(files)}")
                self.stdout.write(f"📁 Additional source files: {len(additional_files)}")
                
                if additional_files:
                    self.stdout.write("\n📄 Additional source files:")
                    for file in additional_files[:10]:  # Show first 10
                        file_path = os.path.join(upload_dir, file)
                        size = os.path.getsize(file_path)
                        size_kb = size / 1024
                        self.stdout.write(f"  - {file} ({size_kb:.1f} KB)")
        else:
            self.stdout.write(self.style.ERROR("❌ Additional sources scraping failed!"))
