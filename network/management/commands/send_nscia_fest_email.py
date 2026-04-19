"""
Send NSCIA outreach email for Suqsphere Fest (HTML, brand-styled).

Usage:
  python manage.py send_nscia_fest_email --only-test
  python manage.py send_nscia_fest_email
  python manage.py send_nscia_fest_email --also-test
"""

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.core.management.base import BaseCommand

NSCIA_RECIPIENTS = [
    "nsciahq@gmail.com",
    "secgen@nscia.com.ng",
    "info@nscia.com.ng",
]

TEST_RECIPIENT = "lucassamson24@gmail.com"

IOS_URL = "https://apps.apple.com/us/app/suqsphere/id6759906810"
PLAY_URL = "https://play.google.com/store/apps/details?id=com.app.suqsphere&hl=en"

SUBJECT = "Suqsphere Fest — Request for collaboration (interfaith football initiative)"

PLAIN_BODY = """As-salaam 'alaykum warahmatullahi wabarakaatuhu,

We write to you on behalf of Suqsphere, a platform committed to fostering community engagement, commerce, and social harmony.

We are currently organizing Suqsphere Fest, a large-scale event designed to bring together individuals from diverse backgrounds in an atmosphere of unity, trade, and cultural exchange. The event will feature buying and selling activities, networking opportunities, and community-building experiences.

As part of our efforts to promote peace and strengthen interfaith relationships in Nigeria, we are planning a symbolic interfaith football match between Muslims and Christians. This initiative is aimed at fostering mutual understanding, reducing religious tensions, and showcasing the power of unity through sports.

In this regard, we respectfully request the support and participation of the Nigerian Supreme Council for Islamic Affairs (NSCIA) in nominating eleven (11) Muslim players to represent the Muslim community in this match.

We believe that your esteemed organization’s involvement will lend credibility and significance to this initiative, while also reinforcing the message of peace, cooperation, and national unity.

We would be honored to further discuss this collaboration and provide additional details about the event at your convenience.

Thank you for your time and consideration. We look forward to your positive response.

Warm regards,
Suqsphere Team
event@suqsphere.com

Download Suqsphere:
iOS: {ios}
Android: {play}
""".format(ios=IOS_URL, play=PLAY_URL)


def build_html_body() -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
 <title>{SUBJECT}</title>
</head>
<body style="margin:0;padding:0;background-color:#fbfaf7;font-family:'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif;color:#1a1a1a;line-height:1.6;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background-color:#fbfaf7;padding:24px 12px;">
    <tr>
      <td align="center">
        <table role="presentation" width="100%" style="max-width:600px;background-color:#ffffff;border:1px solid #e8e0d0;border-radius:16px;overflow:hidden;box-shadow:0 8px 28px rgba(45,38,28,0.08);">
          <tr>
            <td style="background:linear-gradient(135deg,#354b32 0%,#3d5a38 100%);padding:20px 28px;text-align:center;">
              <p style="margin:0;font-size:20px;font-weight:800;color:#fee367;letter-spacing:-0.02em;">SuqSphere</p>
              <p style="margin:6px 0 0;font-size:13px;font-weight:600;color:rgba(255,255,255,0.9);">Ethical social · marketplace · community</p>
            </td>
          </tr>
          <tr>
            <td style="padding:28px 28px 8px;">
              <p style="margin:0 0 18px;font-size:15px;">As-salaam &apos;alaykum warahmatullahi wabarakaatuhu,</p>
              <p style="margin:0 0 14px;font-size:15px;">We write to you on behalf of <strong>Suqsphere</strong>, a platform committed to fostering community engagement, commerce, and social harmony.</p>
              <p style="margin:0 0 14px;font-size:15px;">We are currently organizing <strong>Suqsphere Fest</strong>, a large-scale event designed to bring together individuals from diverse backgrounds in an atmosphere of unity, trade, and cultural exchange. The event will feature buying and selling activities, networking opportunities, and community-building experiences.</p>
              <p style="margin:0 0 14px;font-size:15px;">As part of our efforts to promote peace and strengthen interfaith relationships in Nigeria, we are planning a <strong>symbolic interfaith football match</strong> between Muslims and Christians. This initiative is aimed at fostering mutual understanding, reducing religious tensions, and showcasing the power of unity through sports.</p>
              <p style="margin:0 0 14px;font-size:15px;">In this regard, we respectfully request the support and participation of the <strong>Nigerian Supreme Council for Islamic Affairs (NSCIA)</strong> in nominating <strong>eleven (11) Muslim players</strong> to represent the Muslim community in this match.</p>
              <p style="margin:0 0 14px;font-size:15px;">We believe that your esteemed organization&apos;s involvement will lend credibility and significance to this initiative, while also reinforcing the message of peace, cooperation, and national unity.</p>
              <p style="margin:0 0 14px;font-size:15px;">We would be honored to further discuss this collaboration and provide additional details about the event at your convenience.</p>
              <p style="margin:0 0 22px;font-size:15px;">Thank you for your time and consideration. We look forward to your positive response.</p>
            </td>
          </tr>
          <tr>
            <td style="padding:0 28px 24px;">
              <table role="presentation" cellspacing="0" cellpadding="0" style="width:100%;background-color:#fff9e8;border:1px solid #f5d51a;border-radius:12px;padding:16px 18px;">
                <tr>
                  <td>
                    <p style="margin:0 0 12px;font-size:14px;font-weight:700;color:#354b32;">Get Suqsphere</p>
                    <table role="presentation" cellspacing="0" cellpadding="0">
                      <tr>
                        <td style="padding-right:10px;padding-bottom:8px;">
                          <a href="{IOS_URL}" style="display:inline-block;background-color:#354b32;color:#fee367;text-decoration:none;font-weight:700;font-size:13px;padding:10px 16px;border-radius:10px;">Download on the App&nbsp;Store</a>
                        </td>
                        <td style="padding-bottom:8px;">
                          <a href="{PLAY_URL}" style="display:inline-block;background-color:#f5d51a;color:#1a1a1a;text-decoration:none;font-weight:700;font-size:13px;padding:10px 16px;border-radius:10px;">Get it on Google&nbsp;Play</a>
                        </td>
                      </tr>
                    </table>
                    <p style="margin:10px 0 0;font-size:12px;color:#4a4540;word-break:break-all;">
                      <a href="{IOS_URL}" style="color:#3d5a38;">App Store</a>
                      &nbsp;·&nbsp;
                      <a href="{PLAY_URL}" style="color:#3d5a38;">Google Play</a>
                    </p>
                  </td>
                </tr>
              </table>
            </td>
          </tr>
          <tr>
            <td style="padding:0 28px 28px;">
              <p style="margin:0;font-size:15px;">Warm regards,<br><strong>Suqsphere Team</strong><br>
              <a href="mailto:event@suqsphere.com" style="color:#3d5a38;font-weight:600;">event@suqsphere.com</a></p>
            </td>
          </tr>
          <tr>
            <td style="background-color:#f5f0e6;padding:14px 28px;text-align:center;font-size:11px;color:#4a4540;">
              Sent from Suqsphere · <a href="https://suqsphere.com" style="color:#3d5a38;">suqsphere.com</a>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>
"""


class Command(BaseCommand):
    help = "Send NSCIA Suqsphere Fest outreach email (branded HTML)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--only-test",
            action="store_true",
            help=f"Send only to test address ({TEST_RECIPIENT}).",
        )
        parser.add_argument(
            "--also-test",
            action="store_true",
            help="After NSCIA list, also send a copy to the test address.",
        )

    def handle(self, *args, **options):
        if options["only_test"]:
            recipients = [TEST_RECIPIENT]
        else:
            recipients = list(NSCIA_RECIPIENTS)
            if options["also_test"]:
                recipients.append(TEST_RECIPIENT)

        from_email = getattr(settings, "DEFAULT_FROM_EMAIL", "support@suqsphere.com")
        html = build_html_body()

        for to in recipients:
            msg = EmailMultiAlternatives(
                subject=SUBJECT,
                body=PLAIN_BODY,
                from_email=from_email,
                to=[to],
                headers={"Reply-To": "event@suqsphere.com"},
            )
            msg.attach_alternative(html, "text/html")
            msg.send(fail_silently=False)
            self.stdout.write(self.style.SUCCESS(f"Sent to {to}"))

        self.stdout.write(self.style.SUCCESS(f"Done. {len(recipients)} message(s)."))
