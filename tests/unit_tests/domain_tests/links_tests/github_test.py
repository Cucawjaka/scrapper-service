from domain.links.github import GitHubLink


def test_get_api_path() -> None:
    """Проверяет формирование API пути для GitHub ссылки."""
    link = GitHubLink(url="https://github.com/octocat/Hello-World")

    result = link.get_api_path()

    assert result == "repos/octocat/Hello-World"
