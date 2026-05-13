from src.review_diff import main


def test_main_returns_error_for_missing_file(capsys):
    exit_code = main(["--file", "examples/does_not_exist.diff"])
    captured = capsys.readouterr()

    assert exit_code == 2
    assert "Diff file not found" in captured.out
