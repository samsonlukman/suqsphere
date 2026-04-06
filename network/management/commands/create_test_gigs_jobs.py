"""
Management command to create test gigs and jobs for development/testing
Usage: python manage.py create_test_gigs_jobs
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from network.models import (
    User, ServiceCategory, Gig, JobCategory, JobListing, Currency
)


class Command(BaseCommand):
    help = 'Create test gigs and jobs for development'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Creating test data...'))

        # Get or create users
        try:
            user1 = User.objects.filter(is_staff=False).first()
            user2 = User.objects.filter(is_staff=False).exclude(id=user1.id if user1 else None).first()
            
            if not user1:
                self.stdout.write(self.style.ERROR('No users found. Please create users first.'))
                return
            
            if not user2:
                user2 = user1
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error getting users: {e}'))
            return

        # Get or create currency (NGN)
        currency, _ = Currency.objects.get_or_create(
            currencyName='NGN',
            defaults={'currencySymbol': '₦'}
        )

        # Create Service Categories
        categories_data = [
            {'name': 'Web Development', 'description': 'Website and web application development'},
            {'name': 'Mobile App Development', 'description': 'iOS and Android app development'},
            {'name': 'Graphic Design', 'description': 'Logo, branding, and graphic design'},
            {'name': 'Content Writing', 'description': 'Blog posts, articles, copywriting'},
            {'name': 'Digital Marketing', 'description': 'SEO, social media marketing'},
            {'name': 'Data Analysis', 'description': 'Data processing and analytics'},
        ]
        
        for cat_data in categories_data:
            ServiceCategory.objects.get_or_create(
                name=cat_data['name'],
                defaults={'description': cat_data['description']}
            )

        # Get categories
        web_dev = ServiceCategory.objects.get(name='Web Development')
        mobile_dev = ServiceCategory.objects.get(name='Mobile App Development')
        design = ServiceCategory.objects.get(name='Graphic Design')
        writing = ServiceCategory.objects.get(name='Content Writing')

        # Create test gigs
        gigs_data = [
            {
                'title': 'Build a React Native E-commerce App',
                'description': 'Need a full-stack developer to build an e-commerce mobile app with React Native. Features include product listings, cart, checkout, and payment integration.',
                'category': mobile_dev,
                'required_skills': 'React Native, Node.js, MongoDB, Payment Integration',
                'budget': 500000.00,
                'deadline': timezone.now() + timedelta(days=60),
                'status': 'open',
            },
            {
                'title': 'Design Logo and Brand Identity',
                'description': 'Looking for a talented graphic designer to create a modern logo and complete brand identity package for a tech startup.',
                'category': design,
                'required_skills': 'Adobe Illustrator, Photoshop, Branding',
                'budget': 50000.00,
                'deadline': timezone.now() + timedelta(days=14),
                'status': 'open',
            },
            {
                'title': 'Create WordPress Website',
                'description': 'Need a professional WordPress website for a small business. Must be responsive and SEO optimized.',
                'category': web_dev,
                'required_skills': 'WordPress, PHP, CSS, SEO',
                'budget': 150000.00,
                'deadline': timezone.now() + timedelta(days=30),
                'status': 'open',
            },
            {
                'title': 'Write 10 Blog Posts on Tech Trends',
                'description': 'Looking for an experienced content writer to create 10 high-quality blog posts about emerging tech trends. Each post should be 1000+ words.',
                'category': writing,
                'required_skills': 'Content Writing, SEO, Tech Writing',
                'budget': 100000.00,
                'deadline': timezone.now() + timedelta(days=21),
                'status': 'open',
            },
            {
                'title': 'Develop Django REST API',
                'description': 'Need a backend developer to build a Django REST API for a mobile application. API should handle user authentication, data management, and file uploads.',
                'category': web_dev,
                'required_skills': 'Django, Python, REST API, PostgreSQL',
                'budget': 300000.00,
                'deadline': timezone.now() + timedelta(days=45),
                'status': 'open',
            },
        ]

        for gig_data in gigs_data:
            Gig.objects.get_or_create(
                title=gig_data['title'],
                client=user1,
                defaults={
                    'listing_type': 'hire',
                    'description': gig_data['description'],
                    'category': gig_data['category'],
                    'required_skills': gig_data['required_skills'],
                    'budget': gig_data['budget'],
                    'currency': currency,
                    'deadline': gig_data['deadline'],
                    'status': gig_data['status'],
                }
            )
            self.stdout.write(self.style.SUCCESS(f'✓ Created gig: {gig_data["title"]}'))

        # Create Job Categories
        job_categories_data = [
            {'name': 'Software Engineering', 'description': 'Software development and engineering roles'},
            {'name': 'Design', 'description': 'UI/UX and graphic design roles'},
            {'name': 'Marketing', 'description': 'Digital marketing and content roles'},
            {'name': 'Data Science', 'description': 'Data analysis and science roles'},
        ]

        for cat_data in job_categories_data:
            JobCategory.objects.get_or_create(
                name=cat_data['name'],
                defaults={'description': cat_data['description']}
            )

        # Get job categories
        software_cat = JobCategory.objects.get(name='Software Engineering')
        design_cat = JobCategory.objects.get(name='Design')
        marketing_cat = JobCategory.objects.get(name='Marketing')

        # Create test jobs
        jobs_data = [
            {
                'job_title': 'Senior React Developer',
                'company_name': 'Tech Innovations Ltd',
                'job_type': 'full_time',
                'location': 'Lagos, Nigeria',
                'category': software_cat,
                'description': 'We are looking for an experienced React developer to join our team. You will work on building modern web applications and collaborating with our cross-functional team.',
                'requirements': '5+ years experience with React, JavaScript, TypeScript, Redux. Strong knowledge of REST APIs and modern web development practices.',
                'salary_min': 500000.00,
                'salary_max': 800000.00,
                'salary_type': 'monthly',
            },
            {
                'job_title': 'UI/UX Designer',
                'company_name': 'Creative Solutions',
                'job_type': 'full_time',
                'location': 'Remote',
                'category': design_cat,
                'description': 'Join our design team to create beautiful and intuitive user experiences. Work on various projects including mobile apps and web platforms.',
                'requirements': '3+ years UI/UX design experience. Proficiency in Figma, Adobe XD, and design principles. Portfolio required.',
                'salary_min': 300000.00,
                'salary_max': 500000.00,
                'salary_type': 'monthly',
            },
            {
                'job_title': 'Content Marketing Specialist',
                'company_name': 'Digital Media Hub',
                'job_type': 'part_time',
                'location': 'Abuja, Nigeria',
                'category': marketing_cat,
                'description': 'Seeking a creative content marketing specialist to develop and execute content strategies. Create engaging content for social media, blog, and email campaigns.',
                'requirements': '2+ years content marketing experience. Strong writing skills, knowledge of SEO, social media platforms, and content management systems.',
                'salary_min': 150000.00,
                'salary_max': 250000.00,
                'salary_type': 'monthly',
            },
            {
                'job_title': 'Full Stack Developer Intern',
                'company_name': 'Startup Labs',
                'job_type': 'internship',
                'location': 'Lagos, Nigeria',
                'category': software_cat,
                'description': 'Great opportunity for recent graduates to learn and grow in a fast-paced startup environment. Work on real projects and gain valuable experience.',
                'requirements': 'Knowledge of JavaScript, HTML, CSS. Familiarity with React or Vue.js. Eager to learn and grow.',
                'salary_min': 50000.00,
                'salary_max': 80000.00,
                'salary_type': 'monthly',
            },
            {
                'job_title': 'Contract Django Developer',
                'company_name': 'Web Services Inc',
                'job_type': 'contract',
                'location': 'Remote',
                'category': software_cat,
                'description': 'Looking for an experienced Django developer for a 3-month contract to build and maintain web applications. Remote work available.',
                'requirements': '3+ years Django experience, PostgreSQL, REST APIs, Docker knowledge preferred.',
                'salary_min': 200000.00,
                'salary_max': 350000.00,
                'salary_type': 'monthly',
            },
        ]

        for job_data in jobs_data:
            JobListing.objects.get_or_create(
                job_title=job_data['job_title'],
                company_name=job_data['company_name'],
                employer=user2,
                defaults={
                    'job_type': job_data['job_type'],
                    'location': job_data['location'],
                    'category': job_data['category'],
                    'description': job_data['description'],
                    'requirements': job_data['requirements'],
                    'salary_min': job_data['salary_min'],
                    'salary_max': job_data['salary_max'],
                    'salary_currency': currency,
                    'salary_type': job_data['salary_type'],
                    'is_active': True,
                }
            )
            self.stdout.write(self.style.SUCCESS(f'✓ Created job: {job_data["job_title"]} at {job_data["company_name"]}'))

        self.stdout.write(self.style.SUCCESS('\n✅ Successfully created test gigs and jobs!'))




