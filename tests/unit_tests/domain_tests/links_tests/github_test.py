from domain.links.github import GitHubLink


def test_get_api_path() -> None:
    """Проверяет формирование API пути для GitHub ссылки."""
    link = GitHubLink(url="https://github.com/octocat/Hello-World")

    result = link.get_api_path()

    assert result == "repos/octocat/Hello-World"


def test_github_link_get_issues_path() -> None:
    """Проверяет построение issues path для GitHub ссылки."""
    link = GitHubLink(url="https://github.com/octocat/Hello-World")

    assert link.get_issues_path() == "repos/octocat/Hello-World/issues"
