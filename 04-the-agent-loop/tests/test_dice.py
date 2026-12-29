from agent.execute_tool import execute_tool


def test_roll_stays_on_the_die():
    rolls = {int(execute_tool("roll_dice", {"sides": 6})) for _ in range(200)}

    assert rolls <= {1, 2, 3, 4, 5, 6}
    assert len(rolls) > 1  # not the same number every time


def test_a_die_needs_a_side():
    assert "Invalid arguments" in execute_tool("roll_dice", {"sides": 0})
