#!/usr/bin/env python3
"""Generate SuqSphere Artisan how-it-works PDF to ~/Downloads."""
from pathlib import Path
import re

try:
    from fpdf import FPDF
except ImportError:
    import subprocess
    import sys
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'fpdf2', '-q'])
    from fpdf import FPDF

DOC = Path(__file__).resolve().parent.parent / 'docs' / 'ARTISAN_HOW_IT_WORKS.md'
OUT = Path.home() / 'Downloads' / 'SuqSphere-Artisan-How-It-Works.pdf'


def ascii_safe(text: str) -> str:
    text = text.replace('\u2014', '-').replace('\u2013', '-')
    text = text.replace('\u2018', "'").replace('\u2019', "'")
    text = text.replace('\u201c', '"').replace('\u201d', '"')
    text = text.replace('\u2022', '-').replace('\u00a9', '(c)')
    text = text.replace('\u2192', '->').replace('\u2193', 'v')
    text = re.sub(r'[^\x00-\x7F]+', ' ', text)
    return ' '.join(text.split())


def build_pdf():
    pdf = FPDF()
    pdf.set_margins(18, 18, 18)
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()
    pdf.set_font('Helvetica', 'B', 20)
    pdf.multi_cell(0, 10, ascii_safe('SuqSphere Artisan - How It Works'))
    pdf.ln(4)
    pdf.set_font('Helvetica', '', 11)
    pdf.multi_cell(0, 6, ascii_safe(
        'Expert quotes per job. Client accepts and pays from SuqSphere wallet (Embedly) into escrow. '
        'Expert starts after payment. Client releases funds when satisfied. 5% platform fee on top.'
    ))
    pdf.ln(6)

    sections = [
        ('Overview', [
            'Pricing is negotiated per job - the expert sends a quote after reviewing the request.',
            'No hourly rates on profiles; final price is always in the quote.',
            'Clients pay agreed price PLUS 5% platform fee from their SuqSphere wallet.',
            'Funds move to platform escrow hub until the client releases payment.',
        ]),
        ('Job lifecycle', [
            '1. REQUESTED - Client books expert (optional budget estimate)',
            '2. QUOTED - Expert sends full job quote or inspection fee',
            '3. AWAITING PAYMENT - Client accepts quote',
            '4. CONFIRMED - Client paid from wallet; funds held in escrow',
            '5. IN PROGRESS - Expert starts on-site work (only after payment)',
            '6. COMPLETED - Expert marks done; client releases payment to expert wallet',
        ]),
        ('Client steps', [
            'Find expert -> Book -> Chat on job -> Accept quote -> Pay from wallet -> Wait for work -> Release payment -> Review',
        ]),
        ('Expert steps', [
            'Receive booking -> Chat with client -> Send quote -> Wait for client payment -> Start job -> Mark complete -> Receive quote amount on release',
        ]),
        ('Quote types', [
            'Full job quote - total price for the work.',
            'Inspection fee - call-out / visit fee when price depends on on-site assessment.',
            'Quotes expire after 7 days if not accepted.',
            'Expert can send a new quote if client declines or quote expires.',
        ]),
        ('Money example (N20,000 job)', [
            'Expert quote: N20,000',
            'Platform fee (5%): N1,000',
            'Client pays from wallet: N21,000',
            'Held in escrow hub: N21,000',
            'Expert receives on release: N20,000 (full quoted amount)',
            'SuqSphere keeps: N1,000',
            'Fee is on top of the quote - expert receives what they quoted.',
        ]),
        ('Wallet & escrow flow', [
            'Pay: client wallet -> platform escrow hub (EMBEDLY_ORGAN_HUB_ACCOUNT_NUMBER).',
            'Release: escrow hub -> expert SuqSphere wallet (quote amount only).',
            'Refund: escrow hub -> client wallet (full amount paid, if applicable).',
            'Client must have wallet provisioned and sufficient balance before paying.',
        ]),
        ('Rules for on-site jobs', [
            'Expert cannot start until client has paid into escrow.',
            'Payment amount is locked to the accepted quote - no free-form amounts.',
            'Use job chat (not social DMs) to discuss scope before quoting.',
            'Inspection fee first, then full job quote after site visit when needed.',
            'Off-platform payment voids escrow protection and dispute support.',
        ]),
        ('API endpoints', [
            'POST /api/artisan/book/ - Client creates booking',
            'GET/POST /api/artisan/jobs/{id}/quotes/ - List or send quotes',
            'POST /api/artisan/jobs/{id}/quotes/{qid}/action/ - Accept or reject quote',
            'POST /api/artisan/payments/initialize/ - Pay from client wallet into escrow',
            'POST /api/artisan/payments/verify/ - Check wallet payment status',
            'PATCH /api/artisan/jobs/{id}/status/ - Start, complete, or cancel job',
            'POST /api/artisan/payments/release/ - Release to expert wallet or refund client',
            'GET/POST /api/artisan/jobs/{id}/messages/ - Job-scoped chat',
        ]),
        ('Demo accounts', [
            'Expert usernames: demo_artisan_1 through demo_artisan_10',
            'Password: DemoPass123!',
        ]),
        ('Support', [
            'Disputes: contact SuqSphere support with job ID.',
            'Wallet setup: use Wallet tab in app to provision Embedly virtual account.',
            'Backend deploy: quote endpoints require migration 0082_artisanquote on server.',
        ]),
    ]

    epw = pdf.epw

    for title, bullets in sections:
        pdf.ln(3)
        pdf.set_font('Helvetica', 'B', 13)
        pdf.multi_cell(epw, 7, ascii_safe(title))
        pdf.set_font('Helvetica', '', 10)
        for b in bullets:
            pdf.set_x(pdf.l_margin)
            pdf.multi_cell(epw, 5, ascii_safe('- ' + b))

    pdf.ln(6)
    pdf.set_font('Helvetica', 'I', 9)
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(epw, 5, ascii_safe('Full markdown source: suqsphere/docs/ARTISAN_HOW_IT_WORKS.md'))
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(epw, 5, ascii_safe('Web: suqsphere.com/artisan | Mobile: Hire / Artisans tab | v1.1'))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(OUT))
    print(f'PDF saved to: {OUT}')


if __name__ == '__main__':
    build_pdf()
