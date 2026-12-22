from pricing import total


def test_店内は10パーセント():
    assert total([450, 480], "店内") == 1023


def test_持ち帰りは8パーセント():
    assert total([450, 480], "持ち帰り") == 1004


def test_何も買わなければ0円():
    assert total([], "店内") == 0
