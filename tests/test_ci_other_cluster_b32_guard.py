import pytest
from plugins.dice.dice_plugin import DicePlugin
from plugins.password.password_plugin import PasswordPlugin

@pytest.fixture()
def dice():
    d = DicePlugin(); d.initialize(); d.activate(); return d

@pytest.fixture()
def pw():
    p = PasswordPlugin(); p.initialize(); p.activate(); return p

def test_caps(dice, pw):
    for fn in [
        lambda: dice.roll("2000000d6"),
        lambda: dice.roll("60000d6+60000d6"),
        lambda: dice.roll("1d1000001"),
        lambda: dice.roll(123),
        lambda: dice.roll_dice(count=100001),
        lambda: dice.roll_dice(count="x"),
        lambda: dice.roll_dice(sides=1),
        lambda: dice.advantage(sides="x"),
        lambda: dice.statistics(count=10**9, sides=6),
        lambda: dice.roll_history(limit="x"),
        lambda: pw.generate_password(length=10001),
        lambda: pw.generate_password(length="x"),
        lambda: pw.generate_password(custom_symbols=""),
        lambda: pw.generate_passphrase(num_words=1001),
        lambda: pw.generate_passphrase(separator="x"*1001),
        lambda: pw.generate_pin(length=None),
        lambda: pw.generate_pin(length=10001),
    ]:
        with pytest.raises(ValueError):
            fn()

def test_benign(dice, pw):
    r = dice.roll("2d6+3"); assert len(r.rolls[0]) == 2 and 5 <= r.total <= 15
    assert dice.roll_dice(count=3, sides=20).total >= 3
    assert dice.advantage().total >= 1
    assert dice.statistics(count=2, sides=6)["mean"] == 7.0
    assert len(pw.generate_password(length=16)) == 16
    assert len(pw.generate_pin(length=6)) == 6
    assert pw.generate_passphrase(num_words=4).count("-") >= 3
