# 40. URL Shortener (TinyURL / Bitly)

High-Level Design (HLD), Low-Level Design (LLD), and runnable Python code for a **URL Shortener** supporting **Base62 Encoding**, custom aliases, TTL expiration, click analytics, and **301 vs 302** redirect tradeoffs.

## Contents
- [`hld.md`](hld.md), [`lld.md`](lld.md), `src/` (`models.py`, `encoder.py`, `service.py`, `main.py`, `test_url_shortener.py`)

## Run Locally
```bash
cd "40.url-shortener/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
