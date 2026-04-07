from rest_framework import serializers

from .models import WaitlistEntry


class WaitlistEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = WaitlistEntry
        fields = (
            "full_name",
            "email",
            "phone_number",
            "location",
            "ram_quantity",
            "cow_quantity",
            "food_items",
            "food_custom",
            "notes",
        )

    def validate_phone_number(self, value):
        digits = "".join(c for c in value if c.isdigit() or c == "+")
        if len(digits.replace("+", "")) < 10:
            raise serializers.ValidationError("Enter a valid phone number (at least 10 digits).")
        return value.strip()

    def validate_ram_quantity(self, value):
        if value > 500:
            raise serializers.ValidationError("Ram quantity seems too large. Contact us for bulk orders.")
        return value

    def validate_cow_quantity(self, value):
        if value > 500:
            raise serializers.ValidationError("Cow quantity seems too large. Contact us for bulk orders.")
        return value

    def validate(self, data):
        ram = int(data.get("ram_quantity") or 0)
        cow = int(data.get("cow_quantity") or 0)
        food_items = (data.get("food_items") or "").strip()
        food_custom = (data.get("food_custom") or "").strip()
        if ram == 0 and cow == 0 and not food_items and not food_custom:
            raise serializers.ValidationError(
                "Please order at least one: enter a quantity for ram and/or cow, "
                "or describe food items (use custom field if your items are not on the list)."
            )
        return data
