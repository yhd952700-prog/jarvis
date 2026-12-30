"""Fake test-data generation single exit (Faker, MIT).

Hughes 2026-12-30 global hot patrol: Faker (19,568 stars, MIT,
Copyright (c) 2012 Daniele Faraglia, wheel LICENSE read) was a
missed ten-thousand-star house -- only fakeredis was in the repo.
Used directly as a library to generate seeded fake people/company
rows for testing Bots and workflows without touching real customer
data.  Fail-closed: bad seed/count/locale returns ``None``; locale
is a whitelist, count is capped, no network, deterministic per seed.
"""

from __future__ import annotations

__all__ = ["fake_people"]

_LOCALES = frozenset({
    "en_US", "en_GB", "zh_CN", "zh_TW", "ja_JP", "ko_KR",
    "id_ID", "vi_VN", "th_TH", "de_DE", "fr_FR",
})
_MAX_COUNT = 20


def fake_people(seed: object, count: object,
                locale: object) -> dict | None:
    """Seeded fake rows, or ``None`` if input is invalid."""
    if isinstance(seed, bool) or not isinstance(seed, int):
        return None
    if not -2**31 <= seed < 2**31:
        return None
    if isinstance(count, bool) or not isinstance(count, int):
        return None
    if not 1 <= count <= _MAX_COUNT:
        return None
    if not isinstance(locale, str) or locale not in _LOCALES:
        return None
    from faker import Faker

    fake = Faker(locale)
    Faker.seed(seed)
    people = []
    for _ in range(count):
        people.append({
            "name": fake.name(),
            "company": fake.company(),
            "email": fake.email(),
            "phone": fake.phone_number(),
            "city": fake.city(),
            "country": fake.current_country(),
            "job": fake.job(),
        })
    return {"provider": "Faker", "seed": seed, "locale": locale,
            "count": count, "people": people}
