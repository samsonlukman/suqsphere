"""
Location API endpoints for countries, states, and cities
Uses external APIs for comprehensive location data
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

# REST Countries API base URL
REST_COUNTRIES_API = "https://restcountries.com/v3.1"

# Geonames API (free tier with username 'demo' - replace with your username for production)
GEONAMES_API = "http://api.geonames.org"
GEONAMES_USERNAME = "demo"  # Replace with your Geonames username for better rate limits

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


@api_view(['GET'])
@permission_classes([AllowAny])
def get_states(request):
    """Get list of states/provinces for a given country using Geonames API"""
    country_code = request.query_params.get('country_code', 'NG').upper()
    
    # Check cache first
    cache_key = f'states_{country_code}'
    cached_data = cache.get(cache_key)
    if cached_data:
        return Response(cached_data, status=status.HTTP_200_OK)
    
    # Nigeria has predefined states
    if country_code == 'NG':
        cache.set(cache_key, NIGERIAN_STATES_LIST, CACHE_TIMEOUT)
        return Response(NIGERIAN_STATES_LIST, status=status.HTTP_200_OK)
    
    try:
        # Use Geonames API to get administrative divisions (states/provinces)
        # Geonames API: /childrenJSON?geonameId={countryId}&username={username}
        # First, get the country's geonameId
        country_search_url = f"{GEONAMES_API}/searchJSON"
        country_params = {
            'q': country_code,
            'username': GEONAMES_USERNAME,
            'maxRows': 1,
            'featureClass': 'A'  # Administrative features
        }
        
        country_response = requests.get(country_search_url, params=country_params, timeout=10)
        country_response.raise_for_status()
        country_data = country_response.json()
        
        if not country_data.get('geonames'):
            return Response([], status=status.HTTP_200_OK)
        
        country_geoname_id = country_data['geonames'][0]['geonameId']
        
        # Get children (states/provinces) of the country
        children_url = f"{GEONAMES_API}/childrenJSON"
        children_params = {
            'geonameId': country_geoname_id,
            'username': GEONAMES_USERNAME,
            'maxRows': 500  # Get up to 500 states/provinces
        }
        
        states_response = requests.get(children_url, params=children_params, timeout=10)
        states_response.raise_for_status()
        states_data = states_response.json()
        
        states = []
        if states_data.get('geonames'):
            for admin in states_data['geonames']:
                # Format: {code: "LAGOS", name: "Lagos"}
                admin_code = admin.get('adminCode1', admin.get('geonameId', ''))
                admin_name = admin.get('name', '')
                if admin_code and admin_name:
                    states.append({
                        "code": admin_code.upper().replace(' ', '_'),
                        "name": admin_name
                    })
        
        # Cache for 24 hours (states don't change often)
        cache.set(cache_key, states, CACHE_TIMEOUT * 24)
        
        return Response(states, status=status.HTTP_200_OK)
        
    except requests.RequestException as e:
        print(f"Error fetching states from Geonames API: {e}")
        # Return empty list if API fails
        return Response([], status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([AllowAny])
def get_cities(request):
    """Get list of cities for a given state using Geonames API"""
    country_code = request.query_params.get('country_code', 'NG').upper()
    state_code = request.query_params.get('state_code', '')
    
    if not state_code:
        return Response([], status=status.HTTP_400_BAD_REQUEST)
    
    # Check cache first
    cache_key = f'cities_{country_code}_{state_code}'
    cached_data = cache.get(cache_key)
    if cached_data:
        return Response(cached_data, status=status.HTTP_200_OK)
    
    # Nigeria has predefined cities by state
    if country_code == 'NG' and state_code:
        cities = NIGERIAN_CITIES.get(state_code, [])
        cities_list = [{"code": city.upper().replace(" ", "_"), "name": city} for city in cities]
        # Cache Nigerian cities
        cache.set(cache_key, cities_list, CACHE_TIMEOUT * 24)
        return Response(cities_list, status=status.HTTP_200_OK)
    
    try:
        # Use Geonames API to search for cities in the state
        # First, get the state's geonameId
        state_search_url = f"{GEONAMES_API}/searchJSON"
        state_params = {
            'name_equals': state_code,  # Try to match by admin code or name
            'country': country_code,
            'username': GEONAMES_USERNAME,
            'featureClass': 'A',  # Administrative features
            'maxRows': 10
        }
        
        state_response = requests.get(state_search_url, params=state_params, timeout=10)
        state_response.raise_for_status()
        state_data = state_response.json()
        
        if not state_data.get('geonames'):
            # If direct search fails, try searching cities with admin code
            city_search_url = f"{GEONAMES_API}/searchJSON"
            city_params = {
                'country': country_code,
                'adminCode1': state_code,
                'username': GEONAMES_USERNAME,
                'featureClass': 'P',  # Populated places (cities)
                'maxRows': 100
            }
            
            cities_response = requests.get(city_search_url, params=city_params, timeout=10)
            cities_response.raise_for_status()
            cities_data = cities_response.json()
            
            cities = []
            if cities_data.get('geonames'):
                for place in cities_data['geonames']:
                    city_name = place.get('name', '')
                    if city_name:
                        cities.append({
                            "code": str(place.get('geonameId', '')),
                            "name": city_name
                        })
            
            # Cache for 24 hours
            cache.set(cache_key, cities, CACHE_TIMEOUT * 24)
            return Response(cities, status=status.HTTP_200_OK)
        
        # If we found the state, get its children (cities)
        state_geoname_id = state_data['geonames'][0]['geonameId']
        
        children_url = f"{GEONAMES_API}/childrenJSON"
        children_params = {
            'geonameId': state_geoname_id,
            'username': GEONAMES_USERNAME,
            'featureClass': 'P',  # Populated places
            'maxRows': 200
        }
        
        cities_response = requests.get(children_url, params=children_params, timeout=10)
        cities_response.raise_for_status()
        cities_data = cities_response.json()
        
        cities = []
        if cities_data.get('geonames'):
            for place in cities_data['geonames']:
                city_name = place.get('name', '')
                if city_name:
                    cities.append({
                        "code": str(place.get('geonameId', '')),
                        "name": city_name
                    })
        
        # Cache for 24 hours
        cache.set(cache_key, cities, CACHE_TIMEOUT * 24)
        
        return Response(cities, status=status.HTTP_200_OK)
        
    except requests.RequestException as e:
        print(f"Error fetching cities from Geonames API: {e}")
        # Return empty list if API fails
        return Response([], status=status.HTTP_200_OK)


