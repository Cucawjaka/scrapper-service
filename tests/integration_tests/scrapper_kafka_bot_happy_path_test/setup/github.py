from datetime import datetime

import httpx


async def setup_github_mock(fromdate: datetime) -> None:
    """Настраивает мок сервер гитхаба."""
    info_payload = {
        "httpRequest": {
            "method": "GET",
            "path": "/repos/octocat/Hello-World",
        },
        "httpResponse": {
            "statusCode": 200,
            "headers": {
                "Content-Type": ["application/json"],
            },
            "body": {
                "updated_at": "2026-04-20T12:00:00Z",
            },
        },
    }

    issues_payload = {
        "httpRequest": {
            "method": "GET",
            "path": "/repos/octocat/Hello-World/issues",
            "queryStringParameters": {
                "since": [fromdate.isoformat()],
                "state": ["all"],
            },
        },
        "httpResponse": {
            "statusCode": 200,
            "headers": {
                "Content-Type": ["application/json"],
            },
            "body": [
                {
                    "user": {"login": "octocat"},
                    "created_at": "2026-04-20T12:00:00Z",
                    "updated_at": "2026-04-20T12:00:00Z",
                    "body": "test-body",
                    "title": "test-title",
                },
            ],
        },
    }

    async with httpx.AsyncClient() as client:
        response = await client.put(
            "http://localhost:18081/mockserver/expectation",
            json=info_payload,
            timeout=5.0,
        )
        response.raise_for_status()

        response = await client.put(
            "http://localhost:18081/mockserver/expectation",
            json=issues_payload,
            timeout=5.0,
        )
        response.raise_for_status()
