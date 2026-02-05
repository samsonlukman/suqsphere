# ============================================================
# Ramadan reminders – 10 days (shown at 10am and 9pm each day).
# After 10 days, the app uses REMINDERS_DAY_11_TO_20 for the next 10 days.
# Edit the lists below to change the text; no code change needed.
# ============================================================

# ---------- Days 1–10 (first 10 days) ----------
REMINDERS_DAY_1_TO_10 = [
    "The month of Ramadan is the one in which the Quran was sent down as a guidance for mankind. Prepare your heart with gratitude and intention.",
    "Fasting is not only from food and drink—restrain your tongue from backbiting and your eyes from what displeases Allah.",
    "Whoever does not give up false speech and acting on it, Allah has no need of his giving up food and drink. Let your words be truthful and kind.",
    "The best charity is that given in Ramadan. Give in secret, give in public; every good deed is multiplied in this month.",
    "Seek Laylat al-Qadr in the last ten nights. Increase du'a, Quran, and remembrance in the dark hours before dawn.",
    "Break your fast with dates and water as the Prophet ﷺ did. Share iftar with family and neighbours when you can.",
    "Ramadan is the month of patience; the reward of patience is Paradise. Be patient with yourself and with others.",
    "Do not let fatigue make you miss the last third of the night. Tahajjud in Ramadan is a treasure of nearness to Allah.",
    "Forgive those who wrong you so that Allah may forgive you. Enter the month with a clean heart.",
    "When you fast, you leave your food and drink for Allah. Remember the hungry and the thirsty around the world in your du'a.",
]

# ---------- Days 11–20 (next 10 days) – edit these when the first 10 days are done ----------
REMINDERS_DAY_11_TO_20 = [
    "",  # Day 11 – replace with your reminder
    "",  # Day 12
    "",  # Day 13
    "",  # Day 14
    "",  # Day 15
    "",  # Day 16
    "",  # Day 17
    "",  # Day 18
    "",  # Day 19
    "",  # Day 20
]


def get_reminder_for_day(day_1_based):
    """
    day_1_based: 1–20 (days 1–10 use first list, days 11–20 use second list).
    Returns the reminder text for that day. If day 11–20 not filled, falls back to day 1–10.
    """
    if 1 <= day_1_based <= 10:
        return REMINDERS_DAY_1_TO_10[day_1_based - 1]
    if 11 <= day_1_based <= 20:
        msg = REMINDERS_DAY_11_TO_20[day_1_based - 11]
        if msg and msg.strip():
            return msg.strip()
        # Fallback: use first list (e.g. day 1 message for “day 11” until you fill the list)
        return REMINDERS_DAY_1_TO_10[(day_1_based - 11) % 10]
    # Wrap: 21 -> 1, etc.
    return get_reminder_for_day(((day_1_based - 1) % 20) + 1)
