# Ramadan reminder task

## What it does

- **10am and 9pm** (Africa/Lagos time): every user with a device token gets one Ramadan reminder as a **top popup** in the app and a **notification** in the bell list.
- **Days 1–10**: uses the list `REMINDERS_DAY_1_TO_10` in `ramadan_reminders.py`.
- **Days 11–20**: uses `REMINDERS_DAY_11_TO_20`. After 20 days, the counter wraps back to day 1.

Only the **10am** run advances the day; **9pm** reuses the same day’s message.

## Changing the text

1. Open **`network/notifications/ramadan_reminders.py`**.
2. **First 10 days:** edit the strings in `REMINDERS_DAY_1_TO_10`.
3. **Next 10 days:** edit the strings in `REMINDERS_DAY_11_TO_20` (they start empty). Fill them when you’re ready; if a slot is empty, the app falls back to the first list.

No Celery or server restart needed for text changes; the task reads the file each time.

## Resetting the day counter

The “current day” (1–20) is stored in Django cache with key `ramadan_reminder_day`. To reset (e.g. back to day 1):

```bash
python manage.py shell
>>> from django.core.cache import cache
>>> cache.delete("ramadan_reminder_day")
>>> exit
```

Next 10am run will use day 1 again.

## Celery

- **Task:** `network.notifications.tasks.send_ramadan_reminder`
- **Beat:** two crontab entries in `project4/settings.py` (10:00 and 21:00, `Africa/Lagos`).
- **Load:** sends in batches of 50 users with a 0.4s delay between batches to avoid overloading the server.

Ensure **Celery worker** and **Celery beat** are running on the server (e.g. with the config in `config/celery-worker.service` and `config/celery-beat.service`).
