from django.core.management.base import BaseCommand
from scraper.wcedeportal_scraper import scrape_wcedeportal_papers
import os

class Command(BaseCommand):
    help = 'Scrape examination papers from WCED ePortal'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("🚀 Starting WCED ePortal scraper..."))
        
        # Create the upload directory
        upload_dir = '/home/sonwabile/Desktop/Django/scraped_pdfs'
        os.makedirs(upload_dir, exist_ok=True)
        self.stdout.write(f"📁 Upload directory: {upload_dir}")
        
        self.stdout.write("🌐 Source: wcedeportal.co.za")
        self.stdout.write("📚 Content: Examination papers and resources")
        
        # Run the scraper
        success = scrape_wcedeportal_papers()
        
        if success:
            self.stdout.write(self.style.SUCCESS("✅ WCED ePortal scraping completed successfully!"))
            
            # List downloaded files
            if os.path.exists(upload_dir):
                files = [f for f in os.listdir(upload_dir) if f.endswith('.pdf')]
                wced_files = [f for f in files if f.startswith('WCED_')]
                self.stdout.write(f"📁 Total PDF files: {len(files)}")
                self.stdout.write(f"📁 WCED ePortal files: {len(wced_files)}")
                
                if wced_files:
                    self.stdout.write("\n📄 WCED ePortal files:")
                    for file in wced_files[:10]:  # Show first 10
                        file_path = os.path.join(upload_dir, file)
                        size = os.path.getsize(file_path)
                        size_kb = size / 1024
                        self.stdout.write(f"  - {file} ({size_kb:.1f} KB)")
        else:
            self.stdout.write(self.style.ERROR("❌ WCED ePortal scraping failed!"))
