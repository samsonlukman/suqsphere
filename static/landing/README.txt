SuqSphere landing page assets (PNG)

Place these files in this folder (exact names):
- logo.png
- favicon.png
- hero-shot.png
- og-image.png  (RECOMMENDED: 1200x630 for WhatsApp/link previews)
- screenshot-01.png
- screenshot-02.png
- screenshot-03.png

Optional:
- apple-touch-icon.png
- site.webmanifest

These are referenced by:
- network/templates/network/landing.html
- project4/urls.py (favicon.ico redirect)

Troubleshooting (very important):
1) The landing page expects ALL 3 screenshot files above. If you only add logo/favicon/hero-shot,
   the gallery images will 404 (broken images).

2) Production Nginx serves static from:
   /static/  ->  /home/ubuntu/suqsphere/static/
   So make sure your files exist on the server at:
   /home/ubuntu/suqsphere/static/landing/*.png

Quick test in a browser:
- https://suqsphere.com/static/landing/logo.png
- https://suqsphere.com/static/landing/hero-shot.png
- https://suqsphere.com/static/landing/screenshot-01.png

