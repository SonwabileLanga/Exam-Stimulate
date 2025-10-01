from django.core.management.base import BaseCommand
from exams.models import Subject


class Command(BaseCommand):
    help = 'Set up initial data for the exam simulator'

    def handle(self, *args, **options):
        self.stdout.write('Setting up initial data...')
        
        # Create subjects
        subjects_data = [
            {'name': 'Mathematics', 'code': 'MATH', 'description': 'Mathematics and Mathematical Literacy'},
            {'name': 'Physical Sciences', 'code': 'PHYS', 'description': 'Physics and Chemistry'},
            {'name': 'Life Sciences', 'code': 'LIFE', 'description': 'Biology and Life Sciences'},
            {'name': 'English', 'code': 'ENG', 'description': 'English Home Language and First Additional Language'},
            {'name': 'Afrikaans', 'code': 'AFR', 'description': 'Afrikaans Home Language and First Additional Language'},
            {'name': 'History', 'code': 'HIST', 'description': 'History'},
            {'name': 'Geography', 'code': 'GEO', 'description': 'Geography'},
            {'name': 'Economics', 'code': 'ECON', 'description': 'Economics'},
            {'name': 'Accounting', 'code': 'ACC', 'description': 'Accounting'},
            {'name': 'Business Studies', 'code': 'BUS', 'description': 'Business Studies'},
            {'name': 'Computer Applications Technology', 'code': 'CAT', 'description': 'Computer Applications Technology'},
            {'name': 'Information Technology', 'code': 'IT', 'description': 'Information Technology'},
            {'name': 'Engineering Graphics and Design', 'code': 'EGD', 'description': 'Engineering Graphics and Design'},
            {'name': 'Visual Arts', 'code': 'ART', 'description': 'Visual Arts'},
            {'name': 'Dramatic Arts', 'code': 'DRAMA', 'description': 'Dramatic Arts'},
            {'name': 'Music', 'code': 'MUSIC', 'description': 'Music'},
            {'name': 'Tourism', 'code': 'TOUR', 'description': 'Tourism'},
            {'name': 'Hospitality Studies', 'code': 'HOSP', 'description': 'Hospitality Studies'},
        ]
        
        created_count = 0
        for subject_data in subjects_data:
            subject, created = Subject.objects.get_or_create(
                name=subject_data['name'],
                defaults={
                    'code': subject_data['code'],
                    'description': subject_data['description']
                }
            )
            if created:
                created_count += 1
                self.stdout.write(f'Created subject: {subject.name}')
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully set up {created_count} new subjects. '
                f'Total subjects: {Subject.objects.count()}'
            )
        )
