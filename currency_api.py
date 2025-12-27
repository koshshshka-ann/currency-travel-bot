# currency_api.py
import requests
from dotenv import load_dotenv
import os
from typing import Optional, Dict, Any, List, Tuple
import logging
from functools import lru_cache

load_dotenv()

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CurrencyAPI:
    """API для работы с валютами и курсами exchangerate.host"""
    
    def __init__(self):
        self.base_url = "https://api.exchangerate.host"
        self.access_key = os.getenv("CURRENCY_ACCESS_KEY")
        
        if not self.access_key:
            logger.warning("CURRENCY_ACCESS_KEY не найден в .env файле")
            # Будем использовать free план, но лучше задать ключ
            logger.info("Используется free план API (ограниченные возможности)")
        
        # Базовый набор популярных стран и валют
        self.country_currency_map = self._load_country_currency_map()
        
        # Время ожидания для запросов
        self.timeout = 15
    
    def _load_country_currency_map(self) -> Dict[str, str]:
        """Загружает таблицу соответствия стран и валют"""
        return {
            # Европа
            'россия': 'RUB',
            'russia': 'RUB',
            'русский': 'RUB',
            
            'сша': 'USD',
            'америка': 'USD',
            'united states': 'USD',
            'usa': 'USD',
            
            'китай': 'CNY',
            'china': 'CNY',
            
            # Еврозона
            'германия': 'EUR',
            'germany': 'EUR',
            'deutschland': 'EUR',
            
            'франция': 'EUR',
            'france': 'EUR',
            
            'италия': 'EUR',
            'italy': 'EUR',
            
            'испания': 'EUR',
            'spain': 'EUR',
            'españa': 'EUR',
            
            'нидерланды': 'EUR',
            'netherlands': 'EUR',
            'голландия': 'EUR',
            
            'бельгия': 'EUR',
            'belgium': 'EUR',
            
            'австрия': 'EUR',
            'austria': 'EUR',
            
            'португалия': 'EUR',
            'portugal': 'EUR',
            
            'ирландия': 'EUR',
            'ireland': 'EUR',
            
            'финляндия': 'EUR',
            'finland': 'EUR',
            
            'греция': 'EUR',
            'greece': 'EUR',
            
            'европа': 'EUR',
            'europe': 'EUR',
            
            # Другие страны Европы
            'великобритания': 'GBP',
            'англия': 'GBP',
            'британия': 'GBP',
            'united kingdom': 'GBP',
            'great britain': 'GBP',
            'uk': 'GBP',
            
            'швейцария': 'CHF',
            'switzerland': 'CHF',
            
            'швеция': 'SEK',
            'sweden': 'SEK',
            
            'норвегия': 'NOK',
            'norway': 'NOK',
            
            'дания': 'DKK',
            'denmark': 'DKK',
            
            'польша': 'PLN',
            'poland': 'PLN',
            
            'чехия': 'CZK',
            'czech republic': 'CZK',
            'czechia': 'CZK',
            
            'венгрия': 'HUF',
            'hungary': 'HUF',
            
            'румыния': 'RON',
            'romania': 'RON',
            
            'болгария': 'BGN',
            'bulgaria': 'BGN',
            
            'хорватия': 'HRK',
            'croatia': 'HRK',
            
            'сербия': 'RSD',
            'serbia': 'RSD',
            
            'украина': 'UAH',
            'ukraine': 'UAH',
            
            'беларусь': 'BYN',
            'belarus': 'BYN',
            
            # Азия
            'япония': 'JPY',
            'japan': 'JPY',
            
            'корея': 'KRW',
            'korea': 'KRW',
            'южная корея': 'KRW',
            'south korea': 'KRW',
            
            'индия': 'INR',
            'india': 'INR',
            
            'индонезия': 'IDR',
            'indonesia': 'IDR',
            
            'таиланд': 'THB',
            'thailand': 'THB',
            
            'вьетнам': 'VND',
            'vietnam': 'VND',
            
            'малайзия': 'MYR',
            'malaysia': 'MYR',
            
            'сингапур': 'SGD',
            'singapore': 'SGD',
            
            'филиппины': 'PHP',
            'philippines': 'PHP',
            
            'израиль': 'ILS',
            'israel': 'ILS',
            
            'турция': 'TRY',
            'turkey': 'TRY',
            
            'оаэ': 'AED',
            'арабские эмираты': 'AED',
            'united arab emirates': 'AED',
            
            'саудовская аравия': 'SAR',
            'saudi arabia': 'SAR',
            
            'казахстан': 'KZT',
            'kazakhstan': 'KZT',
            
            'узбекистан': 'UZS',
            'uzbekistan': 'UZS',
            
            'азербайджан': 'AZN',
            'azerbaijan': 'AZN',
            
            'армения': 'AMD',
            'armenia': 'AMD',
            
            'грузия': 'GEL',
            'georgia': 'GEL',
            
            'мьянма': 'MMK',
            'myanmar': 'MMK',
            
            'бангладеш': 'BDT',
            'bangladesh': 'BDT',
            
            'пакистан': 'PKR',
            'pakistan': 'PKR',
            
            'иран': 'IRR',
            'iran': 'IRR',
            
            'иордания': 'JOD',
            'jordan': 'JOD',
            
            'ливан': 'LBP',
            'lebanon': 'LBP',
            
            # Америка
            'канада': 'CAD',
            'canada': 'CAD',
            
            'мексика': 'MXN',
            'mexico': 'MXN',
            
            'бразилия': 'BRL',
            'brazil': 'BRL',
            
            'аргентина': 'ARS',
            'argentina': 'ARS',
            
            'чили': 'CLP',
            'chile': 'CLP',
            
            'перу': 'PEN',
            'peru': 'PEN',
            
            'колумбия': 'COP',
            'colombia': 'COP',
            
            'венесуэла': 'VES',
            'venezuela': 'VES',
            
            'австралия': 'AUD',
            'australia': 'AUD',
            
            'новая зеландия': 'NZD',
            'new zealand': 'NZD',
            
            # Африка
            'египет': 'EGP',
            'egypt': 'EGP',
            
            'юар': 'ZAR',
            'южная африка': 'ZAR',
            'south africa': 'ZAR',
            
            'нигерия': 'NGN',
            'nigeria': 'NGN',
            
            'кения': 'KES',
            'kenya': 'KES',
            
            'эфиопия': 'ETB',
            'ethiopia': 'ETB',
            
            'танзания': 'TZS',
            'tanzania': 'TZS',
            
            'гана': 'GHS',
            'ghana': 'GHS',
            
            'марокко': 'MAD',
            'morocco': 'MAD',
            
            'алжир': 'DZD',
            'algeria': 'DZD',
            
            'тунис': 'TND',
            'tunisia': 'TND',
        }
    
    def _normalize_country_name(self, country_name: str) -> str:
        """Нормализует название страны"""
        return country_name.lower().strip()
    
    def _make_request(self, endpoint: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """Выполняет безопасный HTTP запрос к API"""
        url = f"{self.base_url}/{endpoint}"
        
        if params is None:
            params = {}
        
        # Безопасно добавляем access_key если он есть
        if self.access_key and self.access_key != 'YOUR_API_KEY':
            params['access_key'] = self.access_key
        else:
            # Используем free план
            logger.debug("Используется free план API exchangerate.host")
        
        try:
            logger.debug(f"🌐 Запрос к API: {url}")
            logger.debug(f"📋 Параметры: {params}")
            
            # Безопасный запрос с таймаутом
            response = requests.get(
                url, 
                params=params, 
                timeout=self.timeout,
                headers={'User-Agent': 'TravelFinanceBot/1.0'}
            )
            response.raise_for_status()
            
            data = response.json()
            
            if not data.get('success', False):
                error_msg = data.get('error', {}).get('info', 'Unknown API error')
                logger.error(f"❌ Ошибка API {endpoint}: {error_msg}")
                return {
                    "success": False, 
                    "error": error_msg,
                    "endpoint": endpoint
                }
            
            return data
            
        except requests.exceptions.Timeout:
            logger.error(f"⏱️ Таймаут запроса к {endpoint}")
            return {
                "success": False, 
                "error": "Request timeout",
                "endpoint": endpoint
            }
        except requests.exceptions.ConnectionError:
            logger.error(f"🔌 Ошибка подключения к {endpoint}")
            return {
                "success": False, 
                "error": "Connection error",
                "endpoint": endpoint
            }
        except requests.exceptions.HTTPError as e:
            logger.error(f"🚫 HTTP ошибка {e.response.status_code}: {e}")
            return {
                "success": False, 
                "error": f"HTTP error {e.response.status_code}",
                "endpoint": endpoint
            }
        except requests.RequestException as e:
            logger.error(f"⚠️ Ошибка запроса к {endpoint}: {e}")
            return {
                "success": False, 
                "error": str(e),
                "endpoint": endpoint
            }
        except Exception as e:
            logger.error(f"💥 Неизвестная ошибка в {endpoint}: {e}")
            return {
                "success": False, 
                "error": "Unknown error",
                "endpoint": endpoint
            }
    
    @lru_cache(maxsize=128)
    def get_all_currencies(self) -> Dict[str, str]:
        """Получает список всех поддерживаемых валют с их названиями"""
        data = self._make_request("list")
        
        if not data.get('success'):
            # Возвращаем базовый набор при ошибке
            logger.warning("Не удалось получить список валют, используем базовый набор")
            return {
                'AED': 'United Arab Emirates Dirham',
                'AFN': 'Afghan Afghani',
                'ALL': 'Albanian Lek',
                'AMD': 'Armenian Dram',
                'ANG': 'Netherlands Antillean Guilder',
                'AOA': 'Angolan Kwanza',
                'ARS': 'Argentine Peso',
                'AUD': 'Australian Dollar',
                'AWG': 'Aruban Florin',
                'AZN': 'Azerbaijani Manat',
                'BAM': 'Bosnia-Herzegovina Convertible Mark',
                'BBD': 'Barbadian Dollar',
                'BDT': 'Bangladeshi Taka',
                'BGN': 'Bulgarian Lev',
                'BHD': 'Bahraini Dinar',
                'BIF': 'Burundian Franc',
                'BMD': 'Bermudan Dollar',
                'BND': 'Brunei Dollar',
                'BOB': 'Bolivian Boliviano',
                'BRL': 'Brazilian Real',
                'BSD': 'Bahamian Dollar',
                'BTC': 'Bitcoin',
                'BTN': 'Bhutanese Ngultrum',
                'BWP': 'Botswanan Pula',
                'BYR': 'Belarusian Ruble',
                'BZD': 'Belize Dollar',
                'CAD': 'Canadian Dollar',
                'CDF': 'Congolese Franc',
                'CHF': 'Swiss Franc',
                'CLF': 'Chilean Unit of Account (UF)',
                'CLP': 'Chilean Peso',
                'CNY': 'Chinese Yuan',
                'COP': 'Colombian Peso',
                'CRC': 'Costa Rican Colón',
                'CUC': 'Cuban Convertible Peso',
                'CUP': 'Cuban Peso',
                'CVE': 'Cape Verdean Escudo',
                'CZK': 'Czech Republic Koruna',
                'DJF': 'Djiboutian Franc',
                'DKK': 'Danish Krone',
                'DOP': 'Dominican Peso',
                'DZD': 'Algerian Dinar',
                'EGP': 'Egyptian Pound',
                'ERN': 'Eritrean Nakfa',
                'ETB': 'Ethiopian Birr',
                'EUR': 'Euro',
                'FJD': 'Fijian Dollar',
                'FKP': 'Falkland Islands Pound',
                'GBP': 'British Pound Sterling',
                'GEL': 'Georgian Lari',
                'GGP': 'Guernsey Pound',
                'GHS': 'Ghanaian Cedi',
                'GIP': 'Gibraltar Pound',
                'GMD': 'Gambian Dalasi',
                'GNF': 'Guinean Franc',
                'GTQ': 'Guatemalan Quetzal',
                'GYD': 'Guyanaese Dollar',
                'HKD': 'Hong Kong Dollar',
                'HNL': 'Honduran Lempira',
                'HRK': 'Croatian Kuna',
                'HTG': 'Haitian Gourde',
                'HUF': 'Hungarian Forint',
                'IDR': 'Indonesian Rupiah',
                'ILS': 'Israeli New Sheqel',
                'IMP': 'Manx pound',
                'INR': 'Indian Rupee',
                'IQD': 'Iraqi Dinar',
                'IRR': 'Iranian Rial',
                'ISK': 'Icelandic Króna',
                'JEP': 'Jersey Pound',
                'JMD': 'Jamaican Dollar',
                'JOD': 'Jordanian Dinar',
                'JPY': 'Japanese Yen',
                'KES': 'Kenyan Shilling',
                'KGS': 'Kyrgystani Som',
                'KHR': 'Cambodian Riel',
                'KMF': 'Comorian Franc',
                'KPW': 'North Korean Won',
                'KRW': 'South Korean Won',
                'KWD': 'Kuwaiti Dinar',
                'KYD': 'Cayman Islands Dollar',
                'KZT': 'Kazakhstani Tenge',
                'LAK': 'Laotian Kip',
                'LBP': 'Lebanese Pound',
                'LKR': 'Sri Lankan Rupee',
                'LRD': 'Liberian Dollar',
                'LSL': 'Lesotho Loti',
                'LTL': 'Lithuanian Litas',
                'LVL': 'Latvian Lats',
                'LYD': 'Libyan Dinar',
                'MAD': 'Moroccan Dirham',
                'MDL': 'Moldovan Leu',
                'MGA': 'Malagasy Ariary',
                'MKD': 'Macedonian Denar',
                'MMK': 'Myanma Kyat',
                'MNT': 'Mongolian Tugrik',
                'MOP': 'Macanese Pataca',
                'MRO': 'Mauritanian Ouguiya',
                'MUR': 'Mauritian Rupee',
                'MVR': 'Maldivian Rufiyaa',
                'MWK': 'Malawian Kwacha',
                'MXN': 'Mexican Peso',
                'MYR': 'Malaysian Ringgit',
                'MZN': 'Mozambican Metical',
                'NAD': 'Namibian Dollar',
                'NGN': 'Nigerian Naira',
                'NIO': 'Nicaraguan Córdoba',
                'NOK': 'Norwegian Krone',
                'NPR': 'Nepalese Rupee',
                'NZD': 'New Zealand Dollar',
                'OMR': 'Omani Rial',
                'PAB': 'Panamanian Balboa',
                'PEN': 'Peruvian Nuevo Sol',
                'PGK': 'Papua New Guinean Kina',
                'PHP': 'Philippine Peso',
                'PKR': 'Pakistani Rupee',
                'PLN': 'Polish Zloty',
                'PYG': 'Paraguayan Guarani',
                'QAR': 'Qatari Rial',
                'RON': 'Romanian Leu',
                'RSD': 'Serbian Dinar',
                'RUB': 'Russian Ruble',
                'RWF': 'Rwandan Franc',
                'SAR': 'Saudi Riyal',
                'SBD': 'Solomon Islands Dollar',
                'SCR': 'Seychellois Rupee',
                'SDG': 'Sudanese Pound',
                'SEK': 'Swedish Krona',
                'SGD': 'Singapore Dollar',
                'SHP': 'Saint Helena Pound',
                'SLL': 'Sierra Leonean Leone',
                'SOS': 'Somali Shilling',
                'SRD': 'Surinamese Dollar',
                'STD': 'São Tomé and Príncipe Dobra',
                'SVC': 'Salvadoran Colón',
                'SYP': 'Syrian Pound',
                'SZL': 'Swazi Lilangeni',
                'THB': 'Thai Baht',
                'TJS': 'Tajikistani Somoni',
                'TMT': 'Turkmenistani Manat',
                'TND': 'Tunisian Dinar',
                'TOP': 'Tongan Paʻanga',
                'TRY': 'Turkish Lira',
                'TTD': 'Trinidad and Tobago Dollar',
                'TWD': 'New Taiwan Dollar',
                'TZS': 'Tanzanian Shilling',
                'UAH': 'Ukrainian Hryvnia',
                'UGX': 'Ugandan Shilling',
                'USD': 'United States Dollar',
                'UYU': 'Uruguayan Peso',
                'UZS': 'Uzbekistan Som',
                'VEF': 'Venezuelan Bolívar Fuerte',
                'VND': 'Vietnamese Dong',
                'VUV': 'Vanuatu Vatu',
                'WST': 'Samoan Tala',
                'XAF': 'CFA Franc BEAC',
                'XAG': 'Silver (troy ounce)',
                'XAU': 'Gold (troy ounce)',
                'XCD': 'East Caribbean Dollar',
                'XDR': 'Special Drawing Rights',
                'XOF': 'CFA Franc BCEAO',
                'XPF': 'CFP Franc',
                'YER': 'Yemeni Rial',
                'ZAR': 'South African Rand',
                'ZMK': 'Zambian Kwacha (pre-2013)',
                'ZMW': 'Zambian Kwacha',
                'ZWL': 'Zimbabwean Dollar'
            }
        
        currencies = data.get('currencies', {})
        logger.info(f"✅ Получено {len(currencies)} валют из API")
        return currencies
    
    def get_currency_for_country(self, country_name: str) -> Optional[str]:
        """
        Получает основную валюту для страны.
        Возвращает None если страна не найдена.
        """
        normalized_name = self._normalize_country_name(country_name)
        
        # Прямое соответствие
        if normalized_name in self.country_currency_map:
            currency = self.country_currency_map[normalized_name]
            logger.info(f"🌍 Страна '{country_name}' → валюта: {currency}")
            return currency
        
        # Поиск частичного совпадения
        for country_key, currency in self.country_currency_map.items():
            if (country_key in normalized_name or 
                normalized_name in country_key):
                logger.info(f"🌍 Страна '{country_name}' → найдена валюта: {currency}")
                return currency
        
        logger.warning(f"⚠️  Неизвестная страна: '{country_name}'")
        return None
    
    def get_currencies_for_country(self, country_name: str) -> List[str]:
        """Возвращает список валют для страны"""
        currency = self.get_currency_for_country(country_name)
        return [currency] if currency else []
    
    def validate_currency(self, currency_code: str) -> bool:
        """Проверяет, существует ли валюта"""
        currencies = self.get_all_currencies()
        return currency_code.upper() in currencies
    
    def get_exchange_rate(self, from_currency: str, to_currency: str) -> Optional[float]:
        """Получает курс обмена 1 единицы from_currency в to_currency"""
        # Валидация валют
        if not self.validate_currency(from_currency):
            logger.error(f"❌ Неизвестная исходная валюта: {from_currency}")
            return None
        
        if not self.validate_currency(to_currency):
            logger.error(f"❌ Неизвестная целевая валюта: {to_currency}")
            return None
        
        # Если валюты одинаковые
        if from_currency.upper() == to_currency.upper():
            return 1.0
        
        # Получаем курс через convert endpoint
        data = self.convert_currency(1, from_currency, to_currency)
        
        if data and data.get("success"):
            rate = data.get("result")
            logger.info(f"✅ Курс: 1 {from_currency} = {rate} {to_currency}")
            return rate
        
        logger.error(f"❌ Ошибка получения курса {from_currency}→{to_currency}: {data.get('error', 'Unknown')}")
        return None
    
    def convert_currency(self, amount: float, from_currency: str, to_currency: str) -> Dict[str, Any]:
        """Конвертирует сумму из одной валюты в другую"""
        params = {
            "from": from_currency.upper(),
            "to": to_currency.upper(),
            "amount": amount
        }
        
        data = self._make_request("convert", params)
        
        if data.get('success'):
            logger.info(f"💰 Конвертация: {amount} {from_currency} = {data['result']} {to_currency}")
        
        return data
    
    def get_latest_rates(self, base: str = "USD", symbols: List[str] = None) -> Dict[str, Any]:
        """Получает последние курсы валют"""
        params = {"source": base.upper()}  # В live endpoint используется source вместо base
        
        if symbols:
            valid_symbols = [s.upper() for s in symbols if self.validate_currency(s)]
            if valid_symbols:
                params["currencies"] = ",".join(valid_symbols)
        
        return self._make_request("live", params)
    
    def get_currency_name(self, currency_code: str) -> Optional[str]:
        """Получает название валюты по коду"""
        currencies = self.get_all_currencies()
        return currencies.get(currency_code.upper())
    
    def suggest_countries(self, search_term: str = "") -> List[Tuple[str, str]]:
        """Предлагает страны по поисковому запросу"""
        normalized_search = self._normalize_country_name(search_term)
        
        if not normalized_search:
            # Возвращаем популярные страны
            popular = [
                ('Россия', 'RUB'),
                ('США', 'USD'),
                ('Китай', 'CNY'),
                ('Германия', 'EUR'),
                ('Франция', 'EUR'),
                ('Великобритания', 'GBP'),
                ('Япония', 'JPY'),
                ('Казахстан', 'KZT'),
                ('Турция', 'TRY'),
                ('ОАЭ', 'AED')
            ]
            return popular[:10]
        
        # Ищем совпадения
        suggestions = []
        for country_key, currency in self.country_currency_map.items():
            if normalized_search in country_key:
                # Преобразуем ключ в читаемое название
                readable_name = country_key.capitalize()
                suggestions.append((readable_name, currency))
        
        return suggestions[:15]  # Ограничиваем количество
    
    def test_connection(self) -> bool:
        """Тестирует соединение с API"""
        try:
            data = self._make_request("list")
            if data.get('success'):
                logger.info("✅ Соединение с API успешно установлено")
                return True
            else:
                logger.error(f"❌ API вернуло ошибку: {data.get('error')}")
                return False
        except Exception as e:
            logger.error(f"❌ Ошибка тестирования соединения: {e}")
            return False


# Создаем глобальный экземпляр для удобства использования
currency_api = CurrencyAPI()


# Функции для обратной совместимости
def get_exchange_rate(from_currency: str, to_currency: str) -> Optional[float]:
    """Получает курс обмена (старая функция)"""
    return currency_api.get_exchange_rate(from_currency, to_currency)


def get_currencies_for_country(country_name: str) -> List[str]:
    """Возвращает список валют для страны (старая функция)"""
    return currency_api.get_currencies_for_country(country_name)


def convert_currency(amount: float, from_currency: str, to_currency: str) -> Dict[str, Any]:
    """Конвертирует сумму (старая функция)"""
    return currency_api.convert_currency(amount, from_currency, to_currency)


def get_all_supported_currencies() -> Dict[str, Any]:
    """Получает список всех поддерживаемых валют (старая функция)"""
    # Для обратной совместимости возвращаем в старом формате
    currencies = currency_api.get_all_currencies()
    return {"success": True, "currencies": currencies}


if __name__ == "__main__":
    print("🔄 Тестирование Currency API...")
    
    # Тест соединения
    if currency_api.test_connection():
        print("✅ API доступен")
    else:
        print("⚠️  API недоступен, используются ограниченные возможности")
    
    # Тест стран
    print("\n🌍 Тест определения валюты для страны:")
    test_cases = [
        ("Россия", "RUB"),
        ("США", "USD"),
        ("Китай", "CNY"),
        ("Германия", "EUR"),
        ("НеизвестнаяСтрана", None)
    ]
    
    for country, expected in test_cases:
        result = currency_api.get_currency_for_country(country)
        status = "✅" if result == expected else "❌"
        print(f"{status} '{country}' → {result} (ожидается: {expected})")
    
    # Тест курса
    print("\n💱 Тест получения курса RUB → USD:")
    rate = currency_api.get_exchange_rate("RUB", "USD")
    if rate:
        print(f"✅ Курс: 1 RUB = {rate:.6f} USD")
    else:
        print("❌ Не удалось получить курс")
    
    # Тест конвертации
    print("\n💰 Тест конвертации 1000 RUB в USD:")
    result = currency_api.convert_currency(1000, "RUB", "USD")
    if result.get('success'):
        print(f"✅ 1000 RUB = {result['result']:.2f} USD")
    else:
        print(f"❌ Ошибка: {result.get('error')}")
    
    # Тест предложений стран
    print("\n🔍 Тест предложений стран для 'рос':")
    suggestions = currency_api.suggest_countries("рос")
    for country, currency in suggestions:
        print(f"• {country} → {currency}")

# Добавьте эту строку в самый конец файла:
__all__ = ['currency_api', 'get_exchange_rate', 'get_currencies_for_country', 'convert_currency', 'get_all_supported_currencies']
