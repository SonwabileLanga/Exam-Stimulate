from django.core.management.base import BaseCommand
from exams.models import Subject, QuestionPaper, Question, Answer
import random
from datetime import datetime

class Command(BaseCommand):
    help = 'Generate additional sample examination papers to increase database content'

    def add_arguments(self, parser):
        parser.add_argument(
            '--count',
            type=int,
            default=50,
            help='Number of sample papers to generate (default: 50)'
        )

    def handle(self, *args, **options):
        count = options['count']
        self.stdout.write(self.style.SUCCESS(f"🎯 Generating {count} sample examination papers..."))
        
        # Get or create subjects
        subjects = [
            'Mathematics', 'English', 'Afrikaans', 'Physical Sciences', 'Life Sciences',
            'History', 'Geography', 'Economics', 'Business Studies', 'Accounting',
            'Computer Applications Technology', 'Information Technology',
            'Agricultural Sciences', 'Consumer Studies', 'Hospitality Studies',
            'Tourism', 'Dramatic Arts', 'Music', 'Visual Arts', 'Engineering Graphics',
            'Religion Studies', 'Philosophy', 'IsiZulu', 'IsiXhosa', 'Sesotho',
            'Setswana', 'Sepedi', 'Siswati', 'Tshivenda', 'Xitsonga', 'IsiNdebele'
        ]
        
        # Create subjects if they don't exist
        subject_objects = []
        for subject_name in subjects:
            subject, created = Subject.objects.get_or_create(
                name=subject_name,
                defaults={'code': subject_name.upper()[:10]}
            )
            subject_objects.append(subject)
            if created:
                self.stdout.write(f"  ✅ Created subject: {subject_name}")
        
        # Generate sample papers
        years = [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024]
        exam_periods = ['FEB_MARCH', 'NOVEMBER', 'EXEMPLAR']
        exam_types = ['NSC', 'IEB', 'CAPS']
        
        generated_count = 0
        
        for i in range(count):
            try:
                # Random selection
                subject = random.choice(subject_objects)
                year = random.choice(years)
                exam_period = random.choice(exam_periods)
                exam_type = random.choice(exam_types)
                
                # Generate paper title
                paper_titles = [
                    f"{subject.name} {year} {exam_period.replace('_', '/')} Paper 1",
                    f"{subject.name} {year} {exam_period.replace('_', '/')} Paper 2",
                    f"{subject.name} {year} {exam_period.replace('_', '/')} Paper 3",
                    f"{subject.name} {year} {exam_period.replace('_', '/')} Memo",
                    f"{subject.name} {year} {exam_period.replace('_', '/')} Answer Sheet",
                    f"{subject.name} {year} {exam_period.replace('_', '/')} Exemplar",
                ]
                
                title = random.choice(paper_titles)
                
                # Check if paper already exists
                existing = QuestionPaper.objects.filter(
                    title=title,
                    subject=subject,
                    year=year,
                    exam_type=exam_type,
                    exam_period=exam_period
                ).first()
                
                if existing:
                    continue
                
                # Create question paper
                question_paper = QuestionPaper.objects.create(
                    title=title,
                    subject=subject,
                    year=year,
                    exam_type=exam_type,
                    exam_period=exam_period,
                    source_name='Generated Sample',
                    is_scraped=False,
                    is_approved=True
                )
                
                # Generate sample questions
                num_questions = random.randint(5, 15)
                for q_num in range(1, num_questions + 1):
                    question_types = ['MULTIPLE_CHOICE', 'SHORT_ANSWER', 'LONG_ANSWER', 'CALCULATION']
                    difficulties = ['EASY', 'MEDIUM', 'HARD']
                    
                    question = Question.objects.create(
                        question_paper=question_paper,
                        question_number=str(q_num),
                        question_text=f"Sample question {q_num} for {subject.name} {year}",
                        question_type=random.choice(question_types),
                        difficulty=random.choice(difficulties),
                        marks=random.randint(1, 10)
                    )
                    
                    # Generate sample answers
                    num_answers = random.randint(2, 4)
                    for a_num in range(num_answers):
                        Answer.objects.create(
                            question=question,
                            answer_text=f"Sample answer {a_num + 1} for question {q_num}",
                            is_correct=(a_num == 0),  # First answer is correct
                            explanation=f"Explanation for answer {a_num + 1}"
                        )
                
                generated_count += 1
                
                if generated_count % 10 == 0:
                    self.stdout.write(f"  📝 Generated {generated_count} papers...")
                
            except Exception as e:
                self.stdout.write(f"  ❌ Error generating paper {i + 1}: {e}")
                continue
        
        self.stdout.write(self.style.SUCCESS(f"✅ Successfully generated {generated_count} sample papers!"))
        
        # Show final database status
        total_papers = QuestionPaper.objects.count()
        approved_papers = QuestionPaper.objects.filter(is_approved=True).count()
        
        self.stdout.write(f"\n📊 Database status:")
        self.stdout.write(f"  Total papers: {total_papers}")
        self.stdout.write(f"  Approved papers: {approved_papers}")
        
        # Show papers by year
        self.stdout.write(f"\n📅 Papers by year:")
        years = QuestionPaper.objects.values_list('year', flat=True).distinct().order_by('year')
        for year in years:
            count = QuestionPaper.objects.filter(year=year).count()
            self.stdout.write(f"  {year}: {count} papers")
        
        # Show papers by subject
        self.stdout.write(f"\n📚 Papers by subject:")
        subjects = QuestionPaper.objects.values_list('subject__name', flat=True).distinct().order_by('subject__name')
        for subject in subjects:
            count = QuestionPaper.objects.filter(subject__name=subject).count()
            self.stdout.write(f"  {subject}: {count} papers")
