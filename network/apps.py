from django.apps import AppConfig
import os
import threading
import subprocess
import sys


def _is_windows():
    return sys.platform == 'win32'


def _run_celery_process(cmd, label):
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
                print(f'[CELERY {label}] {line.rstrip()}')
        proc.wait()
    except Exception as e:
        print(f'❌ [CELERY {label}] Error: {e}')


class NetworkConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'network'

    def ready(self):
        # Auto-start Celery Beat + Worker when running runserver and (DEBUG or RUN_CELERY_WITH_SERVER=1)
        # Use RUN_MAIN to prevent duplicate starts in reloader
        if os.environ.get('RUN_MAIN') != 'true':
            return
        if os.environ.get('CELERY_AUTO_STARTED'):
            return
        import sys
        if 'runserver' not in sys.argv and 'runserver_beat' not in sys.argv:
            return
        from django.conf import settings
        run_celery = settings.DEBUG or os.environ.get('RUN_CELERY_WITH_SERVER') == '1'
        if not run_celery:
            return

        os.environ['CELERY_AUTO_STARTED'] = 'true'

        def start_beat():
            print('🔄 [AUTO-START] Starting Celery Beat...')
            cmd = [sys.executable, '-m', 'celery', '-A', 'project4', 'beat', '-l', 'info']
            _run_celery_process(cmd, 'BEAT')

        def start_worker():
            print('🔄 [AUTO-START] Starting Celery Worker...')
            cmd = [sys.executable, '-m', 'celery', '-A', 'project4', 'worker', '-l', 'info']
            if _is_windows():
                cmd.extend(['-P', 'solo'])
            _run_celery_process(cmd, 'WORKER')

        threading.Thread(target=start_beat, daemon=True).start()
        threading.Thread(target=start_worker, daemon=True).start()
        print('✅ [AUTO-START] Celery Beat and Worker starting in background (notifications/tasks will run)')
