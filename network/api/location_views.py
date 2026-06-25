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

# Nigerian Cities by State (major towns / LGAs — users pick the closest match)
NIGERIAN_CITIES = {
    "LAGOS": [
        "Ikeja", "Victoria Island", "Ikoyi", "Lekki", "Ajah", "Surulere", "Yaba", "Gbagada",
        "Maryland", "Mushin", "Agege", "Alimosho", "Apapa", "Badagry", "Epe", "Ikorodu",
        "Festac", "Amuwo-Odofin", "Oshodi", "Isolo", "Egbeda", "Ogba", "Magodo", "Ojodu",
        "Ogudu", "Bariga", "Ketu", "Mile 12", "Shomolu", "Ajegunle",
    ],
    "ABIA": [
        "Umuahia", "Aba", "Arochukwu", "Ohafia", "Isuikwuato", "Bende", "Uzuakoli", "Akwete",
        "Omoba", "Osisioma",
    ],
    "ADAMAWA": [
        "Yola", "Jimeta", "Mubi", "Numan", "Ganye", "Gombi", "Michika", "Hong", "Song",
        "Girei", "Fufore",
    ],
    "AKWA IBOM": [
        "Uyo", "Eket", "Ikot Ekpene", "Oron", "Ikot Abasi", "Abak", "Itu", "Etinan",
        "Ibesikpo", "Mkpat Enin",
    ],
    "ANAMBRA": [
        "Awka", "Onitsha", "Nnewi", "Enugwu-Ukwu", "Ekwulobia", "Ogidi", "Nkpor", "Aguata",
        "Ihiala", "Obosi",
    ],
    "BAUCHI": [
        "Bauchi", "Azare", "Jama'are", "Katagum", "Misau", "Tafawa Balewa", "Darazo",
        "Gamawa", "Dass", "Ningi",
    ],
    "BAYELSA": [
        "Yenagoa", "Brass", "Nembe", "Ogbia", "Sagbama", "Amassoma", "Otuoke", "Ekeremor",
        "Kaiama", "Oporoma",
    ],
    "BENUE": [
        "Makurdi", "Gboko", "Katsina-Ala", "Otukpo", "Adikpo", "Vandeikya", "Zaki-Biam",
        "Aliade", "Ugbokolo", "Naka",
    ],
    "BORNO": [
        "Maiduguri", "Bama", "Dikwa", "Biu", "Ngala", "Gwoza", "Monguno", "Konduga",
        "Damboa", "Askira",
    ],
    "CROSS RIVER": [
        "Calabar", "Ugep", "Ogoja", "Obudu", "Ikom", "Akamkpa", "Obubra", "Igede",
        "Bekwarra", "Biase",
    ],
    "DELTA": [
        "Asaba", "Warri", "Ughelli", "Sapele", "Agbor", "Kwale", "Effurun", "Ozoro",
        "Oleh", "Burutu",
    ],
    "EBONYI": [
        "Abakaliki", "Afikpo", "Onueke", "Isieke", "Ezza", "Abaomege", "Uburu", "Ishielu",
        "Ohaukwu", "Ikwo",
    ],
    "EDO": [
        "Benin City", "Auchi", "Ekpoma", "Uromi", "Ubiaja", "Okada", "Igarra", "Ewu",
        "Irrua", "Fugar",
    ],
    "EKITI": [
        "Ado-Ekiti", "Ikere-Ekiti", "Ilawe-Ekiti", "Oye-Ekiti", "Ikole", "Emure", "Ijero",
        "Aramoko", "Ise", "Efon",
    ],
    "ENUGU": [
        "Enugu", "Nsukka", "Oji-River", "Agbani", "Udi", "Awgu", "Enugu-Ezike", "Obollo-Afor",
        "Ninth Mile", "Eha-Amufu",
    ],
    "FCT": [
        "Abuja", "Garki", "Wuse", "Maitama", "Gwarinpa", "Kubwa", "Nyanya", "Lugbe",
        "Jikwoyi", "Karu", "Asokoro", "Utako", "Dei-Dei", "Bwari", "Gwagwalada",
    ],
    "GOMBE": [
        "Gombe", "Bajoga", "Kumo", "Dukku", "Kaltungo", "Billiri", "Deba", "Nafada",
        "Shongom", "Funakaye",
    ],
    "IMO": [
        "Owerri", "Orlu", "Okigwe", "Mbaise", "Mbano", "Oguta", "Nkwerre", "Ohaji/Egbema",
        "Ideato", "Obowo",
    ],
    "JIGAWA": [
        "Dutse", "Hadejia", "Kazaure", "Gumel", "Ringim", "Birnin Kudu", "Babura", "Kafin Hausa",
        "Gwaram", "Taura",
    ],
    "KADUNA": [
        "Kaduna", "Zaria", "Kafanchan", "Kachia", "Soba", "Ikara", "Zonkwa", "Makarfi",
        "Giwa", "Kagarko",
    ],
    "KANO": [
        "Kano", "Dambatta", "Gaya", "Wudil", "Bichi", "Gwarzo", "Tudun Wada", "Rano",
        "Gezawa", "Ungogo",
    ],
    "KATSINA": [
        "Katsina", "Daura", "Funtua", "Malumfashi", "Kankia", "Dutsin-Ma", "Jibia", "Mani",
        "Batsari", "Kankara",
    ],
    "KEBBI": [
        "Birnin Kebbi", "Argungu", "Zuru", "Yauri", "Jega", "Kamba", "Bagudo", "Maiyama",
        "Suru", "Aleiro",
    ],
    "KOGI": [
        "Lokoja", "Okene", "Idah", "Ankpa", "Ajaokuta", "Kabba", "Anyigba", "Dekina",
        "Isanlu", "Ogaminana",
    ],
    "KWARA": [
        "Ilorin", "Offa", "Omu-Aran", "Patigi", "Kaiama", "Share", "Lafiagi", "Jebba",
        "Erin-Ile", "Bode Saadu",
    ],
    "NASARAWA": [
        "Lafia", "Keffi", "Akwanga", "Karu", "New Karu", "Doma", "Awe", "Wamba",
        "Obi", "Nasarawa",
    ],
    "NIGER": [
        "Minna", "Bida", "Suleja", "Kontagora", "Lapai", "Mokwa", "New Bussa", "Kutigi",
        "Agaie", "Wushishi",
    ],
    "OGUN": [
        "Abeokuta", "Ijebu-Ode", "Sagamu", "Ilaro", "Otta", "Ijebu-Igbo", "Sango-Otta",
        "Ifo", "Iperu", "Owode",
    ],
    "ONDO": [
        "Akure", "Ondo", "Okitipupa", "Owo", "Ikare", "Ore", "Idanre", "Oka-Akoko",
        "Ile-Oluji", "Ifon",
    ],
    "OSUN": [
        "Osogbo", "Ile-Ife", "Ilesa", "Ede", "Ikire", "Ejigbo", "Ikirun", "Ila Orangun",
        "Inisa", "Apomu",
    ],
    "OYO": [
        "Ibadan", "Ogbomoso", "Oyo", "Iseyin", "Saki", "Okeho", "Eruwa", "Igboho",
        "Kishi", "Lanlate",
    ],
    "PLATEAU": [
        "Jos", "Bukuru", "Pankshin", "Shendam", "Langtang", "Wase", "Barkin Ladi", "Mangu",
        "Riyom", "Vom",
    ],
    "RIVERS": [
        "Port Harcourt", "Bonny", "Degema", "Okrika", "Eleme", "Bori", "Buguma", "Omoku",
        "Ahoada", "Abonnema",
    ],
    "SOKOTO": [
        "Sokoto", "Tambuwal", "Wurno", "Gwadabawa", "Illela", "Rabah", "Goronyo", "Bodinga",
        "Isa", "Kebbe",
    ],
    "TARABA": [
        "Jalingo", "Wukari", "Bali", "Takum", "Zing", "Lau", "Gembu", "Ibi", "Serti",
        "Mutum-Biyu",
    ],
    "YOBE": [
        "Damaturu", "Potiskum", "Gashua", "Nguru", "Geidam", "Bade", "Jakusko", "Gujba",
        "Fika", "Machina",
    ],
    "ZAMFARA": [
        "Gusau", "Kaura Namoda", "Anka", "Tsafe", "Talata Mafara", "Bukkuyum", "Maru",
        "Shinkafi", "Zurmi", "Gummi",
    ],
}

# Bump when expanding city lists so cached responses refresh
CITIES_CACHE_VERSION = "3"
COUNTRIES_CACHE_VERSION = "1"
_CACHE_MISS = object()


def _fetch_cdn_json(relative_path):
    """Fetch JSON from location CDN with caching. Returns None on 404/error."""
    cache_key = f'location_cdn_{relative_path.replace("/", "_")}'
    cached = cache.get(cache_key, _CACHE_MISS)
    if cached is not _CACHE_MISS:
        return cached

    url = f"{LOCATION_CDN_BASE}/{relative_path.lstrip('/')}"
    try:
        response = requests.get(url, timeout=20)
        if response.status_code == 404:
            cache.set(cache_key, None, CACHE_TIMEOUT)
            return None
        response.raise_for_status()
        data = response.json()
        cache.set(cache_key, data, CACHE_TIMEOUT)
        return data
    except (requests.RequestException, json.JSONDecodeError, ValueError):
        cache.set(cache_key, None, CACHE_TIMEOUT // 6)
        return None


def _normalize_countries_from_cdn(raw):
    """Normalize CDN countries.json to [{code, name}]."""
    if not raw:
        return []
    out = []
    if isinstance(raw, dict):
        for key, item in raw.items():
            if isinstance(item, dict):
                code = item.get('s2') or item.get('code') or ''
                name = item.get('n') or item.get('name') or key
            else:
                code = ''
                name = str(key)
            if code and name:
                out.append({"code": str(code).upper(), "name": name})
    elif isinstance(raw, list):
        for item in raw:
            if isinstance(item, dict):
                code = item.get('code') or item.get('s2') or ''
                name = item.get('name') or item.get('n') or ''
                if code and name:
                    out.append({"code": str(code).upper(), "name": name})
    return sorted(out, key=lambda row: row['name'].lower())


@api_view(['GET'])
@permission_classes([AllowAny])
def get_countries(request):
    """All countries for sign-up and profile. Market/Artisan service is Nigeria-only."""
    cache_key = f'countries_v{COUNTRIES_CACHE_VERSION}'
    cached_data = cache.get(cache_key)
    if cached_data:
        return Response(cached_data, status=status.HTTP_200_OK)

    countries = _normalize_countries_from_cdn(_fetch_cdn_json('countries.json'))
    if not countries:
        try:
            response = requests.get(f"{REST_COUNTRIES_API}/all?fields=cca2,name", timeout=20)
            response.raise_for_status()
            for item in response.json():
                code = (item.get('cca2') or '').upper()
                names = item.get('name') or {}
                name = names.get('common') or names.get('official') or code
                if code and name:
                    countries.append({"code": code, "name": name})
            countries.sort(key=lambda row: row['name'].lower())
        except requests.RequestException:
            countries = [{"code": "NG", "name": "Nigeria"}]

    cache.set(cache_key, countries, CACHE_TIMEOUT * 24)
    return Response(countries, status=status.HTTP_200_OK)


def _normalize_states_from_cdn(raw):
    """Normalize CDN response to [{code, name}]."""
    if not raw:
        return []
    if isinstance(raw, dict) and raw and all(isinstance(v, dict) for v in raw.values()):
        out = []
        for key, item in raw.items():
            name = item.get('n') or item.get('name') or item.get('state_name') or ''
            code = item.get('s') or item.get('state_code') or item.get('code') or key
            if name:
                out.append({"code": str(code).upper().replace(' ', '_'), "name": name})
        return sorted(out, key=lambda row: row['name'].lower())
    if isinstance(raw, list):
        items = raw
    elif isinstance(raw, dict) and 'states' in raw:
        items = raw['states']
    else:
        items = []
    out = []
    for item in items:
        if isinstance(item, dict):
            name = item.get('name') or item.get('state_name') or item.get('n') or ''
            code = (item.get('state_code') or item.get('id') or item.get('code') or item.get('s') or name)
            if name:
                out.append({"code": str(code).upper().replace(' ', '_'), "name": name})
    return sorted(out, key=lambda row: row['name'].lower())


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

    raw = _fetch_cdn_json(f'states/{country_code.lower()}.json')
    states = _normalize_states_from_cdn(raw)
    cache.set(cache_key, states, CACHE_TIMEOUT)
    return Response(states, status=status.HTTP_200_OK)


def _normalize_cities_from_cdn(raw):
    """Normalize CDN response to [{code, name}]."""
    if not raw:
        return []
    if isinstance(raw, dict) and raw and all(isinstance(v, dict) for v in raw.values()):
        out = []
        for key, item in raw.items():
            name = item.get('n') or item.get('name') or item.get('city_name') or ''
            code = str(item.get('id') or item.get('code') or key or name).upper().replace(' ', '_')
            if name:
                out.append({"code": code, "name": name})
        return sorted(out, key=lambda row: row['name'].lower())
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
            name = item.get('name') or item.get('city_name') or item.get('n') or ''
            code = str(item.get('id') or item.get('code') or name).upper().replace(' ', '_')
            if name:
                out.append({"code": code, "name": name})
        elif isinstance(item, str):
            out.append({"code": item.upper().replace(' ', '_'), "name": item})
    return sorted(out, key=lambda row: row['name'].lower())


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

    cache_key = f'cities_{country_code}_{state_code}_v{CITIES_CACHE_VERSION}'
    cached_data = cache.get(cache_key)
    if cached_data:
        return Response(cached_data, status=status.HTTP_200_OK)

    if country_code == 'NG':
        cities = NIGERIAN_CITIES.get(state_code, [])
        cities_list = [{"code": c.upper().replace(" ", "_"), "name": c} for c in cities]
        cache.set(cache_key, cities_list, CACHE_TIMEOUT * 24)
        return Response(cities_list, status=status.HTTP_200_OK)

    raw = _fetch_cdn_json(f'cites/{country_code.lower()}/{state_code.lower()}.json')
    cities_list = _normalize_cities_from_cdn(raw)
    cache.set(cache_key, cities_list, CACHE_TIMEOUT)
    return Response(cities_list, status=status.HTTP_200_OK)


