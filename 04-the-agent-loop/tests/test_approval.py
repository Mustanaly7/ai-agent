import pytest

from agent.execute_tool import DENIED, execute_tool
from agent.tools import TOOLS, files


@pytest.fixture(autouse=True)
def workspace(tmp_path, monkeypatch):
    folder = (tmp_path / "workspace").resolve()
    folder.mkdir()
    (folder / "todo.txt").write_text("Buy milk")
    monkeypatch.setattr(files, "WORKSPACE", folder)
    return folder


def test_yes_runs_the_tool(workspace):
    execute_tool("delete_file", {"path": "todo.txt"}, approve=lambda name, args: True)

    assert not (workspace / "todo.txt").exists()


def test_no_changes_nothing(workspace):
    result = execute_tool("delete_file", {"path": "todo.txt"}, approve=lambda name, args: False)

    assert result == DENIED
    assert (workspace / "todo.txt").read_text() == "Buy milk"


def test_nobody_to_ask_means_no(workspace):
    assert execute_tool("delete_file", {"path": "todo.txt"}) == DENIED
    assert (workspace / "todo.txt").exists()


def test_the_person_sees_exactly_what_will_run():
    asked = []

    def approve(name, args):
        asked.append((name, args))
        return False

    execute_tool("write_file", {"path": "todo.txt", "content": "Hello"}, approve=approve)

    assert asked == [("write_file", {"path": "todo.txt", "content": "Hello"})]


def test_replacing_a_file_asks(workspace):
    assert execute_tool("write_file", {"path": "todo.txt", "content": "x"}) == DENIED
    assert (workspace / "todo.txt").read_text() == "Buy milk"


def test_creating_a_file_never_asks(workspace):
    def approve(name, args):
        raise AssertionError("A new file destroys nothing, so it should not ask")

    execute_tool("write_file", {"path": "new.txt", "content": "Hello"}, approve=approve)

    assert (workspace / "new.txt").read_text() == "Hello"


# Deciding whether to ask looks at the path, so it can hit the wall too.
def test_path_outside_is_refused_without_asking():
    def approve(name, args):
        raise AssertionError("Nobody should be asked about a path outside the workspace")

    result = execute_tool("write_file", {"path": "../a.txt", "content": "x"}, approve=approve)

    assert "outside the workspace" in result


def test_reading_never_asks():
    def approve(name, args):
        raise AssertionError("Reading should not ask")

    assert execute_tool("read_file", {"path": "todo.txt"}, approve=approve) == "Buy milk"


# If someone adds a tool that changes things, they have to decide on purpose.
def test_which_tools_need_approval():
    assert {tool.name for tool in TOOLS.values() if tool.needs_approval} == {
        "write_file",  # only when it replaces a file
        "append_file",
        "delete_file",
    }
