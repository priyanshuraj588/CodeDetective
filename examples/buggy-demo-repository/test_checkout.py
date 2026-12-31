from checkout import checkout


def test_discount():
    assert checkout([200], 10) == 180
