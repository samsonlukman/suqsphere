from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from network.auction.bidding import BidError, next_minimum_bid, place_bid
from network.auction.conduct import bid_block_reason, record_unpaid_win
from network.auction.schedule import auction_tuesday_for, phase_for
from network.models_auction import AuctionLot, AuctionWeek


User = get_user_model()


class AuctionScheduleTests(TestCase):
    def test_phase_has_countdown(self):
        cycle = phase_for()
        self.assertIn(cycle["phase"], ("submit", "review", "preview", "live"))
        self.assertTrue(cycle["countdown_iso"])
        self.assertEqual(auction_tuesday_for().weekday(), 1)


class AuctionBidTests(TestCase):
    def setUp(self):
        self.seller = User.objects.create_user("seller", "s@example.com", "pass12345")
        self.buyer = User.objects.create_user("buyer", "b@example.com", "pass12345")
        self.other = User.objects.create_user("other", "o@example.com", "pass12345")
        now = timezone.now()
        self.week = AuctionWeek.objects.create(
            auction_date=now.date(),
            submissions_open_at=now - timedelta(days=6),
            review_open_at=now - timedelta(days=5),
            preview_open_at=now - timedelta(days=3),
            bidding_open_at=now - timedelta(hours=1),
            bidding_close_at=now + timedelta(hours=2),
        )
        self.lot = AuctionLot.objects.create(
            seller=self.seller,
            week=self.week,
            title="Test radio",
            description="A radio",
            category="electronics",
            condition="good",
            city="Ibadan",
            state="Oyo",
            starting_bid=Decimal("5000.00"),
            market_value=Decimal("20000.00"),
            status="live",
            opens_at=now - timedelta(hours=1),
            closes_at=now + timedelta(hours=2),
        )

    def test_seller_cannot_bid(self):
        with self.assertRaises(BidError) as ctx:
            place_bid(self.seller, self.lot.pk, 6000)
        self.assertEqual(ctx.exception.code, "own_lot")

    def test_bid_must_meet_minimum(self):
        with self.assertRaises(BidError) as ctx:
            place_bid(self.buyer, self.lot.pk, 100)
        self.assertEqual(ctx.exception.code, "too_low")

    def test_accepted_bid_and_outbid(self):
        _bid, lot, _ = place_bid(self.buyer, self.lot.pk, 5000)
        self.assertEqual(lot.bid_count, 1)
        self.assertEqual(lot.high_bidder_id, self.buyer.id)
        self.assertEqual(next_minimum_bid(lot), Decimal("5500.00"))
        place_bid(self.other, self.lot.pk, 5500)
        lot.refresh_from_db()
        self.assertEqual(lot.high_bidder_id, self.other.id)
        self.assertEqual(lot.bid_count, 2)

    def test_anti_snipe_extends_close(self):
        self.lot.closes_at = timezone.now() + timedelta(seconds=30)
        self.lot.save(update_fields=["closes_at"])
        _, lot, _ = place_bid(self.buyer, self.lot.pk, 5000)
        remaining = (lot.closes_at - timezone.now()).total_seconds()
        self.assertGreaterEqual(remaining, 100)

    def test_anti_snipe_cannot_pass_week_close(self):
        now = timezone.now()
        self.week.bidding_close_at = now + timedelta(seconds=40)
        self.week.save(update_fields=["bidding_close_at"])
        self.lot.closes_at = now + timedelta(seconds=40)
        self.lot.save(update_fields=["closes_at"])
        _, lot, _ = place_bid(self.buyer, self.lot.pk, 5000)
        self.assertLessEqual(lot.closes_at, self.week.bidding_close_at)

    def test_closed_lot_rejects_bid(self):
        past = timezone.now() - timedelta(seconds=5)
        self.week.bidding_close_at = past
        self.week.save(update_fields=["bidding_close_at"])
        self.lot.closes_at = past
        self.lot.save(update_fields=["closes_at"])
        with self.assertRaises(BidError) as ctx:
            place_bid(self.buyer, self.lot.pk, 5000)
        self.assertEqual(ctx.exception.code, "closed")

    def test_two_unpaid_wins_lock_floor(self):
        record_unpaid_win(self.buyer)
        self.assertTrue(bid_block_reason(self.buyer))
        record_unpaid_win(self.buyer)
        self.assertIn("locked", bid_block_reason(self.buyer).lower())

    def test_home_ok(self):
        r = self.client.get(reverse("auction_home"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Deals worth competing for")

    def test_state_lists_bidder_name(self):
        place_bid(self.buyer, self.lot.pk, 5000)
        self.client.force_login(self.other)
        r = self.client.get(f"/api/auction/lots/{self.lot.pk}/state/")
        self.assertEqual(r.status_code, 200)
        row = r.json()["bids"][0]
        self.assertEqual(row["bidder"], "buyer")
        self.assertIn("created_at", row)
        self.assertTrue(row["when_label"].endswith("ago"))

    def test_bid_api_requires_auth(self):
        r = self.client.post(
            f"/api/auction/lots/{self.lot.pk}/bid/",
            {"amount": "5000"},
            content_type="application/json",
        )
        self.assertIn(r.status_code, (401, 403))
