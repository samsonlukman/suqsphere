"""
Create Embedly customer + NGN wallet (virtual account) for users.

Requires EMBEDLY_API_KEY and EMBEDLY_ORGANIZATION_ID in the environment.
On staging, EMBEDLY_SYNTHETIC_CONTACT_FALLBACK (default: on when EMBEDLY_USE_STAGING)
fills missing email / invalid NG phone with unique sample values for Embedly.

Examples:
  python manage.py provision_embedly_wallet --user-id 3
  python manage.py provision_embedly_wallet --username alice
  python manage.py provision_embedly_wallet --missing-only --limit 20
  python manage.py provision_embedly_wallet --missing-only --all-missing
"""
from django.core.management.base import BaseCommand, CommandError
from django.db.models import Q

from network.embedly_client import EmbedlyAPIError
from network.embedly_service import embedly_configured, provision_embedly_wallet
from network.models import User


class Command(BaseCommand):
    help = "Provision Embedly wallet (virtual account) for one or more users"

    def add_arguments(self, parser):
        parser.add_argument("--user-id", type=int, default=None, help="Django user id")
        parser.add_argument("--username", type=str, default=None, help="Username")
        parser.add_argument(
            "--missing-only",
            action="store_true",
            help="Only users without embedly_wallet_id",
        )
        parser.add_argument(
            "--limit",
            type=int,
            default=500,
            help="Max users when using --missing-only (ignored with --all-missing)",
        )
        parser.add_argument(
            "--all-missing",
            action="store_true",
            help="With --missing-only, process every user without a wallet (no row cap)",
        )

    def handle(self, *args, **options):
        if not embedly_configured():
            raise CommandError("Set EMBEDLY_API_KEY and EMBEDLY_ORGANIZATION_ID in the environment.")

        uid = options.get("user_id")
        username = options.get("username")
        missing_only = options.get("missing_only")
        limit = options.get("limit") or 500
        all_missing = options.get("all_missing")

        if uid is not None:
            users = User.objects.filter(pk=uid)
        elif username:
            users = User.objects.filter(username=username)
        elif missing_only:
            qs = User.objects.filter(
                Q(embedly_wallet_id__isnull=True) | Q(embedly_wallet_id="")
            ).order_by("id")
            users = qs if all_missing else qs[:limit]
            if all_missing:
                n = qs.count()
                self.stdout.write(f"Provisioning up to {n} user(s) missing Embedly wallet…")
        else:
            raise CommandError("Specify --user-id USER, --username NAME, or --missing-only")

        users = list(users)
        if not users:
            raise CommandError("No matching users.")

        ok = 0
        failed = 0
        for user in users:
            try:
                data = provision_embedly_wallet(user, bypass_terms_and_kyc_for_cli=True)
            except EmbedlyAPIError as e:
                failed += 1
                self.stderr.write(self.style.ERROR(f"user {user.pk} ({user.username}): {e}"))
                user.embedly_last_error = str(e)[:2000]
                user.save(update_fields=["embedly_last_error"])
                continue
            ok += 1
            va = data.get("virtual_account") or {}
            self.stdout.write(
                self.style.SUCCESS(
                    f"user {user.pk} ({user.username}): wallet={data.get('wallet_id')} "
                    f"VA={va.get('account_number')} {va.get('bank_name')}"
                )
            )
        self.stdout.write(f"Done: {ok} provisioned, {failed} failed, {len(users)} total.")
