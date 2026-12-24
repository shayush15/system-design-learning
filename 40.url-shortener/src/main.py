from service import UrlShortenerService


def run_demo() -> None:
    print("=== URL Shortener Simulation ===")
    svc = UrlShortenerService()
    s1 = svc.shorten("https://algomaster.io/learn/low-level-design")
    s2 = svc.shorten("https://fastapi.tiangolo.com", custom_alias="fastapi")
    print("Generated:", s1.short_code, "->", svc.resolve(s1.short_code))
    print("Custom:", s2.short_code, "->", svc.resolve("fastapi"), "| clicks:", svc.get_clicks("fastapi"))


if __name__ == "__main__":
    run_demo()
