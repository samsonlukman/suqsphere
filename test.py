import csv
from network.models import User

file_path = "inactive.csv"

inactive_users = User.objects.filter(
    is_active="No",
    email__isnull=False
).exclude(email="")

with open(file_path, mode="w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file)
    writer.writerow(["email"])  # header

    for user in inactive_users:
        writer.writerow([user.email])

file_path
