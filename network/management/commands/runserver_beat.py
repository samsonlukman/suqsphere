"""
Run Django development server with Celery Beat and Celery Worker so scheduled
notifications and tasks run automatically.
Usage: python manage.py runserver_beat [addrport]
Requires Redis running (e.g. redis-server). On Windows use: celery -A project4 worker -l info -P solo
"""
import os
import sys
import threading
import subprocess
import time
from django.core.management.base import BaseCommand
from django.core.management import call_command


def _is_windows():
    return sys.platform == 'win32'


class Command(BaseCommand):
    help = 'Run Django server + Celery Beat + Celery Worker (notifications and scheduled tasks run automatically)'

    def add_arguments(self, parser):
        parser.add_argument('addrport', nargs='?', help='Optional ipaddr:port')
        parser.add_argument('--noreload', action='store_false', dest='use_reloader', default=True)
        parser.add_argument('--nothreading', action='store_false', dest='use_threading', default=True)
        parser.add_argument('--insecure', action='store_true', dest='insecure_serving', default=False)

    def run_subprocess(self, cmd, label, stream_prefix):
        """Run a command in a subprocess; stream output in a background thread."""
        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                bufsize=1,
                shell=False,
            )
            for line in iter(proc.stdout.readline, ''):
                if line:
                    self.stdout.write(self.style.WARNING(f'[{stream_prefix}] {line.rstrip()}'))
            proc.wait()
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'[{stream_prefix}] Error: {e}'))

    def run_celery_beat(self):
        cmd = [sys.executable, '-m', 'celery', '-A', 'project4', 'beat', '-l', 'info']
        self.run_subprocess(cmd, None, 'BEAT')

    def run_celery_worker(self):
        # On Windows, Celery worker needs -P solo (no fork)
        cmd = [sys.executable, '-m', 'celery', '-A', 'project4', 'worker', '-l', 'info']
        if _is_windows():
            cmd.extend(['-P', 'solo'])
        self.run_subprocess(cmd, None, 'WORKER')

    def handle(self, *args, **options):
        self.beat_process = None
        self.worker_process = None

        self.stdout.write(self.style.SUCCESS('🔄 Starting Celery Beat...'))
        beat_thread = threading.Thread(target=self.run_celery_beat, daemon=True)
        beat_thread.start()
        time.sleep(1)

        self.stdout.write(self.style.SUCCESS('🔄 Starting Celery Worker...'))
        worker_thread = threading.Thread(target=self.run_celery_worker, daemon=True)
        worker_thread.start()
        time.sleep(2)

        self.stdout.write(self.style.SUCCESS('✅ Celery Beat and Worker are running'))
        self.stdout.write(self.style.SUCCESS('🚀 Starting Django development server...'))
        self.stdout.write('')

        try:
            call_command('runserver', *args, **options)
        except KeyboardInterrupt:
            self.stdout.write(self.style.WARNING('\n🛑 Shutting down...'))

