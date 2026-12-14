from src.viz.events import (
    build_pick_cell,
    build_try,
    build_place,
    build_dead_end,
    build_backtrack,
    build_goal
)


def test_pick_cell():
    event = build_pick_cell(
        (2, 3), [1, 4], "mrv", 5, 10
    )

    assert event["type"] == "pick_cell"
    assert event["candidates"] == [1, 4]


def test_try():
    event = build_try((1, 2), 5, 3, 4, 10)

    assert event["type"] == "try"
    assert event["digit"] == 5


def test_place():
    event = build_place((1, 2), 5, 3, 4, 10)

    assert event["type"] == "place"


def test_dead_end():
    event = build_dead_end(
        (2, 2), "No legal digit", [(2, 1)], 3, 10
    )

    assert event["type"] == "dead_end"
    assert event["culprits"] == [(2, 1)]


def test_backtrack():
    event = build_backtrack((1, 2), 5, 2, 3, 10)

    assert event["type"] == "backtrack"
    assert event["to_depth"] == 2


def test_goal():
    event = build_goal(0, 20)

    assert event["type"] == "goal"


def test_astar_values():
    event = build_goal(3, 10, g=5, h=2)

    assert event["g"] == 5
    assert event["h"] == 2