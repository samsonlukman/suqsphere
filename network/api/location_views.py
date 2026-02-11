"""
Location API endpoints for countries, states, and cities.
Nigeria: built-in lists. Other countries: CDN JSON (countries-states-cities dataset).
"""
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
import requests
from django.core.cache import cache
import json

# Cache timeout (1 hour)
CACHE_TIMEOUT = 3600

# REST Countries API for country list
REST_COUNTRIES_API = "https://restcountries.com/v3.1"

# CDN: countries, states, cities for all countries (no API key)
LOCATION_CDN_BASE = "https://cdn.jsdelivr.net/gh/hassantafreshi/Json-List-of-countries-states-and-cities-in-the-world@main/json"

# Nigerian States (for reference and API)
NIGERIAN_STATES_LIST = [
    {"code": "ABIA", "name": "Abia"},
    {"code": "ADAMAWA", "name": "Adamawa"},
    {"code": "AKWA IBOM", "name": "Akwa Ibom"},
    {"code": "ANAMBRA", "name": "Anambra"},
    {"code": "BAUCHI", "name": "Bauchi"},
    {"code": "BAYELSA", "name": "Bayelsa"},
    {"code": "BENUE", "name": "Benue"},
    {"code": "BORNO", "name": "Borno"},
    {"code": "CROSS RIVER", "name": "Cross River"},
    {"code": "DELTA", "name": "Delta"},
    {"code": "EBONYI", "name": "Ebonyi"},
    {"code": "EDO", "name": "Edo"},
    {"code": "EKITI", "name": "Ekiti"},
    {"code": "ENUGU", "name": "Enugu"},
    {"code": "FCT", "name": "F.C.T. Abuja"},
    {"code": "GOMBE", "name": "Gombe"},
    {"code": "IMO", "name": "Imo"},
    {"code": "JIGAWA", "name": "Jigawa"},
    {"code": "KADUNA", "name": "Kaduna"},
    {"code": "KANO", "name": "Kano"},
    {"code": "KATSINA", "name": "Katsina"},
    {"code": "KEBBI", "name": "Kebbi"},
    {"code": "KOGI", "name": "Kogi"},
    {"code": "KWARA", "name": "Kwara"},
    {"code": "LAGOS", "name": "Lagos"},
    {"code": "NASARAWA", "name": "Nasarawa"},
    {"code": "NIGER", "name": "Niger"},
    {"code": "OGUN", "name": "Ogun"},
    {"code": "ONDO", "name": "Ondo"},
    {"code": "OSUN", "name": "Osun"},
    {"code": "OYO", "name": "Oyo"},
    {"code": "PLATEAU", "name": "Plateau"},
    {"code": "RIVERS", "name": "Rivers"},
    {"code": "SOKOTO", "name": "Sokoto"},
    {"code": "TARABA", "name": "Taraba"},
    {"code": "YOBE", "name": "Yobe"},
    {"code": "ZAMFARA", "name": "Zamfara"},
]

# Nigerian Cities by State (common cities)
NIGERIAN_CITIES = {
    "LAGOS": ["Ikeja", "Victoria Island", "Lekki", "Surulere", "Yaba", "Mushin", "Agege", "Alimosho", "Apapa", "Badagry"],
    "ABIA": ["Umuahia", "Aba", "Arochukwu", "Ohafia"],
    "ADAMAWA": ["Yola", "Jimeta", "Mubi", "Numan"],
    "AKWA IBOM": ["Uyo", "Eket", "Ikot Ekpene", "Oron"],
    "ANAMBRA": ["Awka", "Onitsha", "Nnewi", "Enugwu-Ukwu"],
    "BAUCHI": ["Bauchi", "Azare", "Jama'are", "Katagum"],
    "BAYELSA": ["Yenagoa", "Brass", "Nembe", "Ogbia"],
    "BENUE": ["Makurdi", "Gboko", "Katsina-Ala", "Otukpo"],
    "BORNO": ["Maiduguri", "Bama", "Dikwa", "Biu"],
    "CROSS RIVER": ["Calabar", "Ugep", "Ogoja", "Obudu"],
    "DELTA": ["Asaba", "Warri", "Ughelli", "Sapele"],
    "EBONYI": ["Abakaliki", "Afikpo", "Onueke", "Isieke"],
    "EDO": ["Benin City", "Auchi", "Ekpoma", "Uromi"],
    "EKITI": ["Ado-Ekiti", "Ikere-Ekiti", "Ilawe-Ekiti", "Oye-Ekiti"],
    "ENUGU": ["Enugu", "Nsukka", "Oji-River", "Agbani"],
    "FCT": ["Abuja", "Garki", "Wuse", "Maitama", "Gwarinpa", "Kubwa"],
    "GOMBE": ["Gombe", "Bajoga", "Kumo", "Dukku"],
    "IMO": ["Owerri", "Orlu", "Okigwe", "Mbaise"],
    "JIGAWA": ["Dutse", "Hadejia", "Kazaure", "Gumel"],
    "KADUNA": ["Kaduna", "Zaria", "Kafanchan", "Kachia"],
    "KANO": ["Kano", "Dambatta", "Gaya", "Wudil"],
    "KATSINA": ["Katsina", "Daura", "Funtua", "Malumfashi"],
    "KEBBI": ["Birnin Kebbi", "Argungu", "Zuru", "Yauri"],
    "KOGI": ["Lokoja", "Okene", "Idah", "Ankpa"],
    "KWARA": ["Ilorin", "Offa", "Omu-Aran", "Patigi"],
    "NASARAWA": ["Lafia", "Keffi", "Akwanga", "Karu"],
    "NIGER": ["Minna", "Bida", "Suleja", "Kontagora"],
    "OGUN": ["Abeokuta", "Ijebu-Ode", "Sagamu", "Ilaro"],
    "ONDO": ["Akure", "Ondo", "Okitipupa", "Owo"],
    "OSUN": ["Osogbo", "Ile-Ife", "Ilesa", "Ede"],
    "OYO": ["Ibadan", "Ogbomoso", "Oyo", "Iseyin"],
    "PLATEAU": ["Jos", "Bukuru", "Pankshin", "Shendam"],
    "RIVERS": ["Port Harcourt", "Bonny", "Degema", "Okrika"],
    "SOKOTO": ["Sokoto", "Tambuwal", "Wurno", "Gwadabawa"],
    "TARABA": ["Jalingo", "Wukari", "Bali", "Takum"],
    "YOBE": ["Damaturu", "Potiskum", "Gashua", "Nguru"],
    "ZAMFARA": ["Gusau", "Kaura Namoda", "Anka", "Tsafe"],
}


@api_view(['GET'])
@permission_classes([AllowAny])
def get_countries(request):
    """Get list of all countries from REST Countries API"""
    cache_key = 'countries_list'
    cached_data = cache.get(cache_key)
    
    if cached_data:
        return Response(cached_data, status=status.HTTP_200_OK)
    
    try:
        # Fetch from REST Countries API
        response = requests.get(f"{REST_COUNTRIES_API}/all?fields=name,cca2", timeout=10)
        response.raise_for_status()
        data = response.json()
        
        # Format: [{code: "NG", name: "Nigeria"}, ...]
        countries = [
            {"code": country.get("cca2", ""), "name": country.get("name", {}).get("common", "")}
            for country in data
            if country.get("cca2") and country.get("name", {}).get("common")
        ]
        
        # Sort by name
        countries.sort(key=lambda x: x["name"])
        
        # Cache for 1 hour
        cache.set(cache_key, countries, CACHE_TIMEOUT)
        
        return Response(countries, status=status.HTTP_200_OK)
    except requests.RequestException as e:
        print(f"Error fetching countries from API: {e}")
        # Fallback to basic list if API fails
        fallback_countries = [
            {"code": "NG", "name": "Nigeria"},
            {"code": "GH", "name": "Ghana"},
            {"code": "KE", "name": "Kenya"},
            {"code": "ZA", "name": "South Africa"},
            {"code": "US", "name": "United States"},
            {"code": "GB", "name": "United Kingdom"},
            {"code": "CA", "name": "Canada"},
        ]
        return Response(fallback_countries, status=status.HTTP_200_OK)


def _normalize_states_from_cdn(raw):
    """Normalize CDN response to [{code, name}]."""
    if not raw:
        return []
    if isinstance(raw, list):
        items = raw
    elif isinstance(raw, dict) and 'states' in raw:
        items = raw['states']
    else:
        items = []
    out = []
    for item in items:
        if isinstance(item, dict):
            name = item.get('name') or item.get('state_name') or ''
            code = (item.get('state_code') or item.get('id') or item.get('code') or name)
            if name:
                out.append({"code": str(code).upper().replace(' ', '_'), "name": name})
    return out


@api_view(['GET'])
@permission_classes([AllowAny])
def get_states(request):
    """Get list of states/provinces for a given country. Nigeria: built-in; others: CDN."""
    country_code = request.query_params.get('country_code', 'NG').upper()
    if len(country_code) > 2:
        country_code = country_code[:2]

    cache_key = f'states_{country_code}'
    cached_data = cache.get(cache_key)
    if cached_data:
        return Response(cached_data, status=status.HTTP_200_OK)

    if country_code == 'NG':
        cache.set(cache_key, NIGERIAN_STATES_LIST, CACHE_TIMEOUT)
        return Response(NIGERIAN_STATES_LIST, status=status.HTTP_200_OK)

    try:
        url = f"{LOCATION_CDN_BASE}/states/{country_code}.json"
        r = requests.get(url, timeout=15)
        r.raise_for_status()
        data = r.json()
        states = _normalize_states_from_cdn(data)
        cache.set(cache_key, states, CACHE_TIMEOUT * 24)
        return Response(states, status=status.HTTP_200_OK)
    except requests.RequestException as e:
        print(f"Error fetching states from CDN: {e}")
        return Response([], status=status.HTTP_200_OK)


def _normalize_cities_from_cdn(raw):
    """Normalize CDN response to [{code, name}]."""
    if not raw:
        return []
    if isinstance(raw, list):
        items = raw
    elif isinstance(raw, dict) and 'cities' in raw:
        items = raw['cities']
    elif isinstance(raw, dict) and 'city' in raw:
        items = raw['city'] if isinstance(raw['city'], list) else [raw['city']]
    else:
        items = []
    out = []
    for item in items:
        if isinstance(item, dict):
            name = item.get('name') or item.get('city_name') or ''
            code = str(item.get('id') or item.get('code') or name).upper().replace(' ', '_')
            if name:
                out.append({"code": code, "name": name})
        elif isinstance(item, str):
            out.append({"code": item.upper().replace(' ', '_'), "name": item})
    return out


@api_view(['GET'])
@permission_classes([AllowAny])
def get_cities(request):
    """Get list of cities for a given state. Nigeria: built-in; others: CDN."""
    country_code = request.query_params.get('country_code', 'NG').upper()
    state_code = (request.query_params.get('state_code', '') or '').strip().upper().replace(' ', '_')

    if not state_code:
        return Response([], status=status.HTTP_400_BAD_REQUEST)
    if len(country_code) > 2:
        country_code = country_code[:2]

    cache_key = f'cities_{country_code}_{state_code}'
    cached_data = cache.get(cache_key)
    if cached_data:
        return Response(cached_data, status=status.HTTP_200_OK)

    if country_code == 'NG':
        cities = NIGERIAN_CITIES.get(state_code, [])
        cities_list = [{"code": c.upper().replace(" ", "_"), "name": c} for c in cities]
        cache.set(cache_key, cities_list, CACHE_TIMEOUT * 24)
        return Response(cities_list, status=status.HTTP_200_OK)

    try:
        url = f"{LOCATION_CDN_BASE}/cites/{country_code}/{state_code}.json"
        r = requests.get(url, timeout=15)
        if r.status_code == 404:
            r = requests.get(f"{LOCATION_CDN_BASE}/cities/{country_code}/{state_code}.json", timeout=15)
        if r.status_code != 200:
            return Response([], status=status.HTTP_200_OK)
        data = r.json()
        cities = _normalize_cities_from_cdn(data)
        cache.set(cache_key, cities, CACHE_TIMEOUT * 24)
        return Response(cities, status=status.HTTP_200_OK)
    except requests.RequestException as e:
        print(f"Error fetching cities from CDN: {e}")
        return Response([], status=status.HTTP_200_OK)


