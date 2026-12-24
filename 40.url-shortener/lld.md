# URL Shortener — Low-Level Design (LLD)

## 1. UML Class Diagram
```mermaid
classDiagram
    direction LR
    class UrlShortenerService {
        +shorten(long_url, custom_alias, ttl_seconds) ShortUrl
        +resolve(short_code, now) str
        +get_stats(short_code) int
    }
    class Base62Encoder {
        +encode(int num) str
    }
    UrlShortenerService --> Base62Encoder : generates codes
```

## 2. Runnable Code Layout (`40.url-shortener/src/`)
- [`src/models.py`](src/models.py), [`src/encoder.py`](src/encoder.py), [`src/service.py`](src/service.py), [`src/main.py`](src/main.py), [`src/test_url_shortener.py`](src/test_url_shortener.py)
