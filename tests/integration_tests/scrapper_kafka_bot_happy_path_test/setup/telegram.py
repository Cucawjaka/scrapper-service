import httpx

MOCK_TELEGRAM_URL = "http://localhost:18080"


async def setup_telegram_mock(bot_token: str) -> None:
    """Настраивает мок сервер телеграма."""
    delete_webhook_payload = {
        "httpRequest": {
            "method": "POST",
            "path": f"/bot{bot_token}/deleteWebhook",
        },
        "httpResponse": {
            "statusCode": 200,
            "headers": {
                "Content-Type": ["application/json"],
            },
            "body": {
                "ok": True,
                "result": True,
            },
        },
    }
    set_my_commands_payload = {
        "httpRequest": {
            "method": "POST",
            "path": f"/bot{bot_token}/setMyCommands",
        },
        "httpResponse": {
            "statusCode": 200,
            "headers": {
                "Content-Type": ["application/json"],
            },
            "body": {
                "ok": True,
                "result": True,
            },
        },
    }
    get_me_payload = {
        "httpRequest": {
            "method": "POST",
            "path": f"/bot{bot_token}/getMe",
        },
        "httpResponse": {
            "statusCode": 200,
            "headers": {
                "Content-Type": ["application/json"],
            },
            "body": {
                "ok": True,
                "result": {
                    "id": 123456789,
                    "is_bot": True,
                    "first_name": "TestBot",
                    "username": "test_bot",
                    "can_join_groups": True,
                    "can_read_all_group_messages": False,
                    "supports_inline_queries": False,
                },
            },
        },
    }
    send_message_payload = {
        "httpRequest": {
            "method": "POST",
            "path": f"/bot{bot_token}/sendMessage",
        },
        "httpResponse": {
            "statusCode": 200,
            "headers": {
                "Content-Type": ["application/json"],
            },
            "body": {
                "ok": True,
                "result": {
                    "message_id": 1,
                    "date": 1776700000,
                    "chat": {
                        "id": 123456,
                        "type": "private",
                    },
                    "text": "ok",
                },
            },
        },
    }
    get_updates_payload = {
        "httpRequest": {
            "method": "POST",
            "path": f"/bot{bot_token}/getUpdates",
        },
        "httpResponse": {
            "statusCode": 200,
            "delay": {
                "timeUnit": "SECONDS",
                "value": 10,
            },
            "headers": {
                "Content-Type": ["application/json"],
            },
            "body": {
                "ok": True,
                "result": [],
            },
        },
    }

    async with httpx.AsyncClient() as client:
        for payload in (
            delete_webhook_payload,
            set_my_commands_payload,
            get_me_payload,
            send_message_payload,
            get_updates_payload,
        ):
            response = await client.put(
                f"{MOCK_TELEGRAM_URL}/mockserver/expectation",
                json=payload,
                timeout=5.0,
            )
            response.raise_for_status()
