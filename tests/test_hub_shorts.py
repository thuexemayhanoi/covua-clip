import copy

from hub_shorts import matrix as M


def test_shorts_sound():
    assert M.check(*M.load()) == []


def test_check_catches_bad_rows():
    d, kw = M.load()
    for change in (lambda x: x["shorts"].pop(), lambda x: x["shorts"][1].update(seconds=20), lambda x: x["shorts"][1]["clips"][0]["moves"].append("Qh5"),
                   lambda x: x["shorts"][0].update(long_video="WCL999"), lambda x: x["shorts"][3].update(title_vi="Marshall 1912")):
        bad = copy.deepcopy(d)
        change(bad)
        assert M.check(bad, kw)
