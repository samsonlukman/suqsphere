"""
Django management command to run both development server and Celery Beat.
Usage: python manage.py runserver_beat
"""
import os
import sys
import threading
import subprocess
import signal
import time
from django.core.management.base import BaseCommand
from django.core.management import call_command
from django.conf import settings


class Command(BaseCommand):
    help = 'Run Django development server and Celery Beat together'

    def add_arguments(self, parser):
        parser.add_argument(
            'addrport',
            nargs='?',
            help='Optional port number, or ipaddr:port',
        )
        parser.add_argument(
            '--noreload',
            action='store_false',
            dest='use_reloader',
            default=True,
            help='Tells Django to NOT use the auto-reloader.',
        )
        parser.add_argument(
            '--nothreading',
            action='store_false',
            dest='use_threading',
            default=True,
            help='Tells Django to NOT use threading.',
        )
        parser.add_argument(
            '--insecure',
            action='store_true',
            dest='insecure_serving',
            default=False,
            help='Allows serving static files even if DEBUG is False.',
        )

    def run_celery_beat(self):
        """Run Celery Beat in a subprocess"""
        try:
            self.stdout.write(self.style.SUCCESS('🔄 Starting Celery Beat in background...'))
            process = subprocess.Popen(
                [sys.executable, '-m', 'celery', '-A', 'project4', 'beat', '-l', 'info'],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                bufsize=1
            )
            
            # Store process reference
            self.beat_process = process
            
            # Stream output
            for line in iter(process.stdout.readline, ''):
                if line:
                    self.stdout.write(self.style.WARNING(f'[CELERY BEAT] {line.strip()}'))
            
            process.wait()
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'❌ Celery Beat error: {e}'))

    def handle(self, *args, **options):
        self.beat_process = None
        
        try:
            # Start Celery Beat in a separate thread
            beat_thread = threading.Thread(target=self.run_celery_beat, daemon=True)
            beat_thread.start()
            
            # Give Celery Beat a moment to start
            time.sleep(2)
            
            self.stdout.write(self.style.SUCCESS('✅ Celery Beat is running in background'))
            self.stdout.write(self.style.SUCCESS('🚀 Starting Django development server...'))
            self.stdout.write('')
            
            # Start Django development server (this blocks)
            call_command('runserver', *args, **options)
            
        except KeyboardInterrupt:
            self.stdout.write(self.style.WARNING('\n🛑 Shutting down...'))
            if self.beat_process:
                try:
                    self.beat_process.terminate()
                    self.beat_process.wait(timeout=5)
                    self.stdout.write(self.style.SUCCESS('✅ Celery Beat stopped'))
                except subprocess.TimeoutExpired:
                    self.beat_process.kill()
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f'❌ Error stopping Celery Beat: {e}'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'❌ Error: {e}'))
            if self.beat_process:
                try:
                    self.beat_process.terminate()
                except:
                    pass

