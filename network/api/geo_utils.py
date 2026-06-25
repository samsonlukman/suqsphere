"""Geolocation helpers for expert proximity search."""
import math
from decimal import Decimal
from typing import Optional, Tuple

# Approximate centroids for Nigerian states (fallback when profile has no GPS).
NIGERIA_STATE_CENTROIDS = {
    'abia': (5.4527, 7.5248),
    'adamawa': (9.3265, 12.3984),
    'akwa ibom': (4.9057, 7.8537),
    'anambra': (6.2209, 6.9370),
    'bauchi': (10.3158, 9.8442),
    'bayelsa': (4.7719, 6.0699),
    'benue': (7.3369, 8.7404),
    'borno': (11.8333, 13.1500),
    'cross river': (5.8702, 8.5985),
    'delta': (5.5320, 5.8982),
    'ebonyi': (6.2649, 8.0137),
    'edo': (6.3350, 5.6037),
    'ekiti': (7.6233, 5.2209),
    'enugu': (6.4584, 7.5464),
    'fct': (9.0765, 7.3986),
    'abuja': (9.0765, 7.3986),
    'gombe': (10.2891, 11.1673),
    'imo': (5.4920, 7.0260),
    'jigawa': (12.2280, 9.5616),
    'kaduna': (10.5105, 7.4165),
    'kano': (12.0022, 8.5920),
    'katsina': (12.9908, 7.6018),
    'kebbi': (12.4539, 4.1975),
    'kogi': (7.7337, 6.6906),
    'kwara': (8.9669, 4.3874),
    'lagos': (6.5244, 3.3792),
    'nasarawa': (8.5386, 8.3206),
    'niger': (9.6000, 6.5500),
    'ogun': (6.9980, 3.4738),
    'ondo': (7.2507, 5.2103),
    'osun': (7.5629, 4.5200),
    'oyo': (7.3775, 3.9470),
    'plateau': (9.8965, 8.8583),
    'rivers': (4.8156, 7.0498),
    'sokoto': (13.0059, 5.2476),
    'taraba': (7.9994, 10.7739),
    'yobe': (11.7480, 11.9662),
    'zamfara': (12.1704, 6.6599),
}

# Major cities for finer fallback when state alone is too coarse.
NIGERIA_CITY_CENTROIDS = {
    'lagos': (6.5244, 3.3792),
    'ikeja': (6.6018, 3.3515),
    'lekki': (6.4474, 3.5562),
    'victoria island': (6.4281, 3.4219),
    'abuja': (9.0765, 7.3986),
    'port harcourt': (4.8156, 7.0498),
    'kano': (12.0022, 8.5920),
    'ibadan': (7.3775, 3.9470),
    'benin': (6.3350, 5.6037),
    'enugu': (6.4584, 7.5464),
    'kaduna': (10.5105, 7.4165),
    'warri': (5.5160, 5.7500),
    'calabar': (4.9517, 8.3220),
    'uyo': (5.0370, 7.9128),
    'owerri': (5.4920, 7.0260),
    'jos': (9.8965, 8.8583),
    'abeokuta': (7.1608, 3.3487),
    'akure': (7.2507, 5.2103),
}


def _to_float(value) -> Optional[float]:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance in kilometres."""
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def expert_coordinates(profile) -> Optional[Tuple[float, float]]:
    """Return (lat, lng) for an artisan profile, using GPS or text-location fallback."""
    lat = _to_float(getattr(profile, 'latitude', None))
    lng = _to_float(getattr(profile, 'longitude', None))
    if lat is not None and lng is not None:
        return lat, lng

    city = (profile.city or '').strip().lower()
    if city:
        for key, coords in NIGERIA_CITY_CENTROIDS.items():
            if key in city or city in key:
                return coords

    state = (profile.state or '').strip().lower()
    if state in NIGERIA_STATE_CENTROIDS:
        return NIGERIA_STATE_CENTROIDS[state]
    for key, coords in NIGERIA_STATE_CENTROIDS.items():
        if key in state or state in key:
            return coords

    return None


def distance_to_expert_km(user_lat: float, user_lng: float, profile) -> Optional[float]:
    coords = expert_coordinates(profile)
    if not coords:
        return None
    return round(haversine_km(user_lat, user_lng, coords[0], coords[1]), 1)


def parse_coords(lat_raw, lng_raw) -> Optional[Tuple[float, float]]:
    lat = _to_float(lat_raw)
    lng = _to_float(lng_raw)
    if lat is None or lng is None:
        return None
    if not (-90 <= lat <= 90 and -180 <= lng <= 180):
        return None
    return lat, lng


def save_profile_coords(profile, lat_raw, lng_raw) -> bool:
    coords = parse_coords(lat_raw, lng_raw)
    if not coords:
        return False
    profile.latitude = Decimal(str(round(coords[0], 6)))
    profile.longitude = Decimal(str(round(coords[1], 6)))
    return True
