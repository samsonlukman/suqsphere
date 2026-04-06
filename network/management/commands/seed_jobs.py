"""
Populate the job board with sample listings (safe to run multiple times).

Usage:
  python manage.py seed_jobs
  python manage.py seed_jobs --employer-id 2
"""
from django.core.management.base import BaseCommand
from network.models import User, JobCategory, JobListing, Currency


# (title, company, job_type, location, category_name, description, requirements, sal_min, sal_max, salary_type)
JOBS = [
    (
        'Senior Backend Engineer',
        'SuqSphere Labs',
        'full_time',
        'Lagos, Nigeria',
        'Software Engineering',
        'Design and ship APIs, work with mobile and web teams, improve reliability and security.',
        'Python/Django or Node, PostgreSQL, REST, 4+ years experience.',
        600000,
        950000,
        'monthly',
    ),
    (
        'Product Designer',
        'Northwind Digital',
        'remote',
        'Remote',
        'Design',
        'Own UX for consumer apps; run research, prototypes, and handoff to engineering.',
        'Figma, design systems, 3+ years product design.',
        400000,
        700000,
        'monthly',
    ),
    (
        'DevOps Engineer',
        'CloudBridge Africa',
        'contract',
        'Remote',
        'Software Engineering',
        'CI/CD, Docker/Kubernetes, monitoring, incident response for a growing SaaS.',
        'AWS or GCP, Terraform, GitHub Actions, on-call experience a plus.',
        450000,
        650000,
        'monthly',
    ),
    (
        'Customer Success Manager',
        'BrightPay',
        'full_time',
        'Abuja, Nigeria',
        'Marketing',
        'Onboard SMB clients, run QBRs, reduce churn, work with sales and product.',
        '2+ years CS or account management, excellent written English.',
        280000,
        420000,
        'monthly',
    ),
    (
        'Data Analyst',
        'Retail Insights Co',
        'full_time',
        'Lagos, Nigeria',
        'Data Science',
        'Build dashboards, support merchandising with SQL and spreadsheets.',
        'SQL, Excel/Sheets, basic Python; retail or e-commerce a plus.',
        250000,
        380000,
        'monthly',
    ),
    (
        'Mobile Engineer (React Native)',
        'PocketApps',
        'full_time',
        'Remote',
        'Software Engineering',
        'Ship features on iOS/Android, performance, offline, and app store releases.',
        'React Native, TypeScript, 3+ years shipping apps.',
        550000,
        820000,
        'monthly',
    ),
    (
        'HR Generalist',
        'PeopleFirst NG',
        'full_time',
        'Port Harcourt, Nigeria',
        'Operations',
        'Recruiting, policies, payroll liaison, employee relations for 80-person org.',
        'Degree + 2 years HR; familiarity with Nigerian labour context.',
        180000,
        260000,
        'monthly',
    ),
    (
        'Frontend Developer',
        'ShopLocal NG',
        'part_time',
        'Remote',
        'Software Engineering',
        'Part-time: implement marketing sites and seller dashboards in React.',
        'React, CSS, accessibility basics, 15–20 hrs/week.',
        120000,
        200000,
        'monthly',
    ),
    (
        'Social Media Manager',
        'Vibe Agency',
        'contract',
        'Lagos, Nigeria',
        'Marketing',
        '3-month contract: content calendar, community, reporting for fashion brand.',
        'Portfolio of brand accounts; Canva/CapCut; metrics-driven.',
        200000,
        320000,
        'monthly',
    ),
    (
        'QA Engineer',
        'FinTrust Systems',
        'full_time',
        'Lagos, Nigeria',
        'Software Engineering',
        'Manual + automation testing for fintech web and mobile; regression ownership.',
        'API testing, Cypress or Playwright, attention to detail.',
        300000,
        480000,
        'monthly',
    ),
    (
        'Technical Writer',
        'DocsPro',
        'contract',
        'Remote',
        'Software Engineering',
        'Write developer docs and API references for B2B API product.',
        'Samples required; OpenAPI experience preferred.',
        150000,
        250000,
        'monthly',
    ),
    (
        'Office Administrator',
        'Metro Logistics',
        'full_time',
        'Ibadan, Nigeria',
        'Operations',
        'Front desk, vendor coordination, scheduling, light bookkeeping.',
        'Organized, MS Office, driver’s license preferred.',
        120000,
        160000,
        'monthly',
    ),
    (
        'Machine Learning Intern',
        'AI4Good NGO',
        'internship',
        'Remote',
        'Data Science',
        'Assist with data cleaning and model evaluation for health outreach project.',
        'Python, pandas, coursework in ML; stipend role.',
        80000,
        100000,
        'monthly',
    ),
    (
        'Brand Designer',
        'Studio Ember',
        'contract',
        'Remote',
        'Design',
        'Packaging and campaign visuals for FMCG launch.',
        'Illustrator, Photoshop, print-ready files.',
        250000,
        400000,
        'monthly',
    ),
    (
        'Sales Development Rep',
        'ScaleUp CRM',
        'full_time',
        'Remote',
        'Marketing',
        'Outbound to qualify leads for AE team; CRM hygiene and sequences.',
        '1+ year SDR/BDR, resilient, great on email and calls.',
        200000,
        280000,
        'monthly',
    ),
    (
        'Security Engineer',
        'ShieldSec',
        'remote',
        'Remote',
        'Software Engineering',
        'Appsec reviews, threat modelling, assist with compliance prep.',
        'OWASP, secure SDLC, 4+ years software or security engineering.',
        700000,
        1100000,
        'monthly',
    ),
    (
        'Executive Assistant',
        'Founder Office',
        'full_time',
        'Lagos, Nigeria',
        'Operations',
        'Calendar, travel, inbox for CEO; discretion and speed required.',
        '2+ years EA experience, professional English.',
        220000,
        300000,
        'monthly',
    ),
    (
        'Growth Marketer',
        'EdTech Rise',
        'full_time',
        'Remote',
        'Marketing',
        'Own paid social and lifecycle experiments; work with product on onboarding.',
        'Meta/Google ads, analytics, A/B testing mindset.',
        350000,
        520000,
        'monthly',
    ),
]


class Command(BaseCommand):
    help = 'Create sample JobListing rows for the Jobs section (skips duplicates by title+company+employer).'

    def add_arguments(self, parser):
        parser.add_argument(
            '--employer-id',
            type=int,
            default=None,
            help='User id to use as employer (default: first non-staff user)',
        )

    def handle(self, *args, **options):
        employer_id = options.get('employer_id')
        if employer_id:
            try:
                employer = User.objects.get(pk=employer_id, is_staff=False)
            except User.DoesNotExist:
                self.stderr.write(self.style.ERROR(f'No user with id={employer_id}'))
                return
        else:
            employer = User.objects.filter(is_staff=False).first()
            if not employer:
                self.stderr.write(self.style.ERROR('No non-staff users found. Create a user first.'))
                return

        currency, _ = Currency.objects.get_or_create(
            currencyName='NGN',
            defaults={'currencySymbol': '₦'},
        )

        cat_map = {}
        for name, desc in [
            ('Software Engineering', 'Software development roles'),
            ('Design', 'Design and creative'),
            ('Marketing', 'Marketing and growth'),
            ('Data Science', 'Data and analytics'),
            ('Operations', 'HR, admin, and operations'),
        ]:
            c, _ = JobCategory.objects.get_or_create(name=name, defaults={'description': desc})
            cat_map[name] = c

        created = 0
        skipped = 0
        for row in JOBS:
            (
                job_title,
                company_name,
                job_type,
                location,
                category_name,
                description,
                requirements,
                sal_min,
                sal_max,
                salary_type,
            ) = row
            category = cat_map.get(category_name)
            obj, was_created = JobListing.objects.get_or_create(
                job_title=job_title,
                company_name=company_name,
                employer=employer,
                defaults={
                    'job_type': job_type,
                    'location': location,
                    'category': category,
                    'description': description,
                    'requirements': requirements,
                    'salary_min': sal_min,
                    'salary_max': sal_max,
                    'salary_currency': currency,
                    'salary_type': salary_type,
                    'is_active': True,
                    'is_closed': False,
                },
            )
            if was_created:
                created += 1
                self.stdout.write(self.style.SUCCESS(f'+ {job_title} @ {company_name}'))
            else:
                skipped += 1

        self.stdout.write(self.style.SUCCESS(f'Done. Created {created}, skipped (already exist) {skipped}.'))
