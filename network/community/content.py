"""Static content pools for community bot posts and comments (no external API)."""

from __future__ import annotations

import hashlib
import random

# 20 West African Muslim personas
COMMUNITY_BOT_PROFILES = [
    {"first_name": "Ahmad", "last_name": "Hassan", "username": "ahmad_hassan", "state": "KANO", "about": "Trader in Kano. Grateful for this ummah. Family, halal business, and good neighbours."},
    {"first_name": "Fatima", "last_name": "Bello", "username": "fatima_bello", "state": "LAGOS", "about": "Lagos-based mother and entrepreneur. Love modest fashion and community trade."},
    {"first_name": "Ibrahim", "last_name": "Musa", "username": "ibrahim_musa", "state": "KADUNA", "about": "Kaduna. Logistics by day, Qur'an and football with the boys on weekends."},
    {"first_name": "Aisha", "last_name": "Okonkwo", "username": "aisha_okonkwo", "state": "ABIA", "about": "Aba markets taught me hustle with barakah. Here for honest deals."},
    {"first_name": "Yusuf", "last_name": "Adebayo", "username": "yusuf_adebayo", "state": "OYO", "about": "Ibadan roots. Tech curious, always learning something useful for the community."},
    {"first_name": "Khadijah", "last_name": "Danjuma", "username": "khadijah_danjuma", "state": "FCT", "about": "Abuja. Event planner and home cook. Sharing tips and kindness."},
    {"first_name": "Umar", "last_name": "Sule", "username": "umar_sule", "state": "SOKOTO", "about": "Sokoto. Agriculture and dates. Early riser, grateful heart."},
    {"first_name": "Halima", "last_name": "Abubakar", "username": "halima_abubakar", "state": "BORNO", "about": "Maiduguri. Teacher. Believes small acts of sadaqah change streets."},
    {"first_name": "Abdul", "last_name": "Malik", "username": "abdul_malik", "state": "RIVERS", "about": "Port Harcourt. Marine services. Family man, community first."},
    {"first_name": "Zainab", "last_name": "Eze", "username": "zainab_eze", "state": "ENUGU", "about": "Enugu. Fashion reseller. Modest, bold, and always fair on price."},
    {"first_name": "Said", "last_name": "Lawal", "username": "said_lawal", "state": "KWARA", "about": "Ilorin. Mechanic workshop owner. Straight talk and good workmanship."},
    {"first_name": "Maryam", "last_name": "Yusuf", "username": "maryam_yusuf", "state": "BAUCHI", "about": "Bauchi. Nurse. Shares health reminders and neighbourly advice."},
    {"first_name": "Hamza", "last_name": "Chukwu", "username": "hamza_chukwu", "state": "ANAMBRA", "about": "Onitsha trader. Loves fair trade and Friday Jumu'ah with friends."},
    {"first_name": "Ruqayyah", "last_name": "Nnamdi", "username": "ruqayyah_nnamdi", "state": "DELTA", "about": "Warri. Food vendor. Spreads warmth one plate at a time."},
    {"first_name": "Tariq", "last_name": "Bakare", "username": "tariq_bakare", "state": "OGUN", "about": "Abeokuta. Student and part-time tutor. Curious mind, calm spirit."},
    {"first_name": "Amina", "last_name": "Okafor", "username": "amina_okafor_edo", "state": "EDO", "about": "Benin City. Artisan jewellery. Craft, patience, and trust."},
    {"first_name": "Bilal", "last_name": "Ogundipe", "username": "bilal_ogundipe", "state": "OSUN", "about": "Osogbo. Photographer. Captures community moments with respect."},
    {"first_name": "Sumayyah", "last_name": "Akintola", "username": "sumayyah_akintola", "state": "OGUN", "about": "Lagos outskirts. Hijab stylist. Building sisters up in business."},
    {"first_name": "Mustapha", "last_name": "Garba", "username": "mustapha_garba", "state": "KATSINA", "about": "Katsina. Grain merchant. Early market runs and evening dhikr."},
    {"first_name": "Hafsat", "last_name": "Abdullahi", "username": "hafsat_abdullahi", "state": "NIGER", "about": "Minna. Bookshop owner. Knowledge, adab, and community reading circles."},
]

POST_OPENINGS = [
    "Assalamu alaikum everyone,",
    "Good morning fam,",
    "Salam from my corner of Nigeria,",
    "Alhamdulillah for a new day,",
    "Evening check-in,",
    "Quick thought this afternoon,",
    "Sharing something light today,",
    "Community reminder:",
    "From the marketplace today,",
    "Grateful post:",
]

POST_TOPICS = [
    "let us remember to verify sellers before payment on SuqSphere.",
    "small businesses here are doing amazing halal-friendly work.",
    "who else is listing household essentials and pantry staples this week?",
    "kindness in comments goes a long way — reply with adab.",
    "support your local tailor, baker, and phone repair guy on the app.",
    "barakah in trade is better than rushing a bad deal.",
    "if you bought something recently, leave an honest review.",
    "let us make the feed useful: share skills, not gossip.",
    "anyone in {state} with reliable delivery contacts?",
    "today I am grateful for family, health, and a calm heart.",
    "tip: clear photos and honest titles sell faster on the marketplace.",
    "let us welcome new members with one encouraging line.",
    "share one thing you are working on — someone may help.",
    "remember sadaqah does not have to be big to matter.",
    "who is attending Jumu'ah early tomorrow? May it be accepted.",
    "hydrate, pray on time, and check on a neighbour today.",
    "the best deals I have seen this month were from patient sellers.",
    "if you are selling food items, mention expiry dates clearly.",
    "community grows when we buy from each other with trust.",
    "may Allah ease the affairs of everyone hustling halal.",
]

POST_CLOSINGS = [
    "What do you think?",
    "Drop your state if you relate.",
    "May we all benefit.",
    "Barakallahu feekum.",
    "Let me know in the comments.",
    "Share if this helps someone.",
    "Stay blessed.",
    "See you on the feed.",
]

COMMENT_TEMPLATES = [
    "Masha Allah, well said.",
    "This is so needed. Jazakumullah khair.",
    "You spoke my mind today.",
    "Alhamdulillah — thanks for sharing.",
    "Wise words. Saving this mentally.",
    "Exactly. Trust and clarity win.",
    "May Allah put barakah in your hustle.",
    "I needed this reminder today.",
    "Beautifully said, akhi/ukhti.",
    "Facts. More of this on the feed please.",
    "Subhanallah, so true about patience in trade.",
    "Commenting to boost this — more people should see it.",
    "You are right about supporting local sellers.",
    "This made me smile. Alhamdulillah.",
    "Great post. Following for more updates.",
    "Could not agree more.",
    "Short and beneficial — thank you.",
    "May Allah reward you for the reminder.",
    "I shared this with my group chat.",
    "Solid advice for the marketplace.",
]


def _rng(seed: str) -> random.Random:
    h = hashlib.sha256(seed.encode()).hexdigest()
    return random.Random(int(h[:16], 16))


def generate_post_text(bot_username: str, day_index: int, slot: str) -> str:
    r = _rng(f"{bot_username}:{day_index}:{slot}")
    opening = r.choice(POST_OPENINGS)
    topic = r.choice(POST_TOPICS)
    closing = r.choice(POST_CLOSINGS)
    state_label = bot_username.split("_")[0].title()
    topic = topic.replace("{state}", state_label)
    return f"{opening} {topic} {closing}"


def generate_post_contents(count: int = 400) -> list[str]:
    texts = []
    profiles = COMMUNITY_BOT_PROFILES
    day = 0
    while len(texts) < count:
        for i, profile in enumerate(profiles):
            for slot in ("morning", "evening"):
                if len(texts) >= count:
                    break
                texts.append(generate_post_text(profile["username"], day, slot))
        day += 1
    return texts


def pick_post_engagement(
    seed: str,
    *,
    max_bot_likes: int = 19,
) -> tuple[int, int, int]:
    """
    Per-post uneven engagement: (reaction_display_boost, bot_like_count, comment_count).
    Displayed reactions = real bot likes + boost (varies e.g. 14–47).
    """
    r = _rng(f"engagement:{seed}")
    comment_count = r.randint(5, 19)
    target_reactions = r.randint(14, 47)
    bot_likes = r.randint(0, min(max_bot_likes, target_reactions))
    boost = max(0, target_reactions - bot_likes)
    # Avoid the old default fingerprint (20 boost + 19 likes).
    if boost == 20 and bot_likes >= 18:
        boost = r.randint(8, 26)
        bot_likes = min(max_bot_likes, max(0, target_reactions - boost))
    return boost, bot_likes, comment_count


def pick_comments_for_post(post_text: str, commenter_usernames: list[str], count: int = 19) -> list[tuple[str, str]]:
    """Return list of (username, message) for commenters."""
    r = _rng(f"comments:{post_text[:80]}:{len(commenter_usernames)}")
    chosen = commenter_usernames[:]
    r.shuffle(chosen)
    chosen = chosen[:count]
    messages = []
    used = set()
    for uname in chosen:
        for _ in range(8):
            msg = r.choice(COMMENT_TEMPLATES)
            if msg not in used or len(used) > 12:
                break
        used.add(msg)
        messages.append((uname, msg))
    return messages
