from django.apps import AppConfig
import os
import threading
import subprocess
import sys


class NetworkConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'network'

    def ready(self):
        # Only start Celery Beat automatically in development (DEBUG=True)
        # Use RUN_MAIN to prevent duplicate starts in reloader
        if os.environ.get('RUN_MAIN') == 'true':
            from django.conf import settings
            if settings.DEBUG and not os.environ.get('CELERY_BEAT_STARTED'):
                # Set environment variable to prevent multiple starts
                os.environ['CELERY_BEAT_STARTED'] = 'true'
                
                def start_celery_beat():
                    """Start Celery Beat in background thread"""
                    try:
                        print('🔄 [AUTO-START] Starting Celery Beat for development...')
                        process = subprocess.Popen(
                            [sys.executable, '-m', 'celery', '-A', 'project4', 'beat', '-l', 'info'],
                            stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT,
                            universal_newlines=True,
                            bufsize=1
                        )
                        # Stream output
                        for line in iter(process.stdout.readline, ''):
                            if line:
                                print(f'[CELERY BEAT] {line.strip()}')
                    except Exception as e:
                        print(f'❌ [AUTO-START] Failed to start Celery Beat: {e}')
                
                # Start in daemon thread (will stop when main process stops)
                beat_thread = threading.Thread(target=start_celery_beat, daemon=True)
                beat_thread.start()
