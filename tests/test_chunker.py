from kasauti.chunker import find_units, units_touched

SAMPLE = """import os

def first():
    return 1

@decorator
def second():
    return 2

class Box:
    def size(self):
        return 3
"""


def test_finds_all_units():
    units = find_units(SAMPLE)
    names = [u["name"] for u in units]
    assert names == ["first", "second", "Box"]


def test_unit_lines():
    units = find_units(SAMPLE)
    assert units[0]["start"] == 3
    assert units[0]["end"] == 4


def test_decorator_line_is_included():
    units = find_units(SAMPLE)
    assert units[1]["start"] == 6


def test_units_touched():
    units = find_units(SAMPLE)
    touched = units_touched(units, [8])
    assert [u["name"] for u in touched] == ["second"]


def test_change_outside_any_unit():
    units = find_units(SAMPLE)
    assert units_touched(units, [1]) == []


def test_broken_code_gives_none():
    assert find_units("def (") is None