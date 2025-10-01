#!/usr/bin/env python3
"""
Test script to verify the exam simulator setup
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

def test_models():
    """Test that models can be imported and used"""
    print("Testing models...")
    
    try:
        from exams.models import Subject, QuestionPaper, Question, Answer
        from scraper.models import ScrapingJob, ScrapedPaper
        
        # Test creating a subject
        subject, created = Subject.objects.get_or_create(
            name="Test Mathematics",
            defaults={'code': 'TEST', 'description': 'Test subject'}
        )
        
        if created:
            print("✓ Created test subject")
        else:
            print("✓ Test subject already exists")
        
        # Test creating a question paper
        paper, created = QuestionPaper.objects.get_or_create(
            title="Test Paper 2024",
            subject=subject,
            year=2024,
            exam_type='NSC',
            exam_period='NOVEMBER',
            defaults={'total_marks': 100, 'duration_minutes': 180}
        )
        
        if created:
            print("✓ Created test question paper")
        else:
            print("✓ Test question paper already exists")
        
        # Test creating a question
        question, created = Question.objects.get_or_create(
            question_paper=paper,
            question_number="1",
            question_text="What is 2 + 2?",
            defaults={'question_type': 'MULTIPLE_CHOICE', 'marks': 2}
        )
        
        if created:
            print("✓ Created test question")
        else:
            print("✓ Test question already exists")
        
        # Test creating an answer
        answer, created = Answer.objects.get_or_create(
            question=question,
            answer_text="4",
            defaults={'is_correct': True, 'explanation': '2 + 2 = 4'}
        )
        
        if created:
            print("✓ Created test answer")
        else:
            print("✓ Test answer already exists")
        
        print("✓ All models working correctly")
        return True
        
    except Exception as e:
        print(f"✗ Model test failed: {e}")
        return False

def test_scraper():
    """Test scraper functionality"""
    print("\nTesting scraper...")
    
    try:
        from scraper.scrapers import ScraperService, EducationGovZaScraper, WCEDePortalScraper
        
        # Test scraper classes can be instantiated
        edu_scraper = EducationGovZaScraper()
        wced_scraper = WCEDePortalScraper()
        
        print("✓ Scraper classes instantiated successfully")
        
        # Test creating a scraping job
        from scraper.models import ScrapingJob
        job = ScrapingJob.objects.create(
            source='EDUCATION_GOV_ZA',
            url='https://www.education.gov.za/test',
            status='PENDING'
        )
        
        print("✓ Scraping job created successfully")
        
        # Clean up test job
        job.delete()
        print("✓ Test data cleaned up")
        
        return True
        
    except Exception as e:
        print(f"✗ Scraper test failed: {e}")
        return False

def test_api():
    """Test API functionality"""
    print("\nTesting API...")
    
    try:
        from api.fastapi_app import app
        from exams.serializers import SubjectSerializer, QuestionPaperSerializer
        from exams.models import Subject, QuestionPaper
        
        # Test serializers
        subject = Subject.objects.first()
        if subject:
            serializer = SubjectSerializer(subject)
            print("✓ Subject serializer working")
        
        paper = QuestionPaper.objects.first()
        if paper:
            serializer = QuestionPaperSerializer(paper)
            print("✓ Question paper serializer working")
        
        print("✓ API components working correctly")
        return True
        
    except Exception as e:
        print(f"✗ API test failed: {e}")
        return False

def test_database():
    """Test database connectivity"""
    print("\nTesting database...")
    
    try:
        from django.db import connection
        cursor = connection.cursor()
        cursor.execute("SELECT 1")
        result = cursor.fetchone()
        
        if result[0] == 1:
            print("✓ Database connection successful")
            return True
        else:
            print("✗ Database query failed")
            return False
            
    except Exception as e:
        print(f"✗ Database test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("=" * 50)
    print("South African Exam Simulator - Setup Test")
    print("=" * 50)
    
    tests = [
        test_database,
        test_models,
        test_scraper,
        test_api
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
    
    print("\n" + "=" * 50)
    print(f"Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("✓ All tests passed! The application is ready to run.")
        print("\nTo start the application, run:")
        print("  python start_server.py")
        print("\nThen visit:")
        print("  - Main app: http://localhost:8000")
        print("  - Admin: http://localhost:8000/admin")
        print("  - API docs: http://localhost:8001/docs")
    else:
        print("✗ Some tests failed. Please check the errors above.")
        return 1
    
    return 0

if __name__ == '__main__':
    sys.exit(main())
