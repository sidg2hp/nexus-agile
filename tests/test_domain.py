from nexus.domain import Board


def test_fixture():
    b = Board()
    assert len(b.tickets()) == 6 and b.starts()["Theo Lim"] == 4
    assert "Mira Shah" not in b.starts()
    assert Board(github=False, hotfix=True).starts()["Theo Lim"] == 0
    assert len(Board(hotfix=True).tickets()) == 7
