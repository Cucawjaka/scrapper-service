import asyncio

import httpx
import pytest

from application.dto.link import LinkDTO

MOCK_TELEGRAM_URL = "http://localhost:18080"
VERIFY_TIMEOUT_SECONDS = 120.0
VERIFY_RETRY_SECONDS = 2.0
EXPECTED_TELEGRAM_MESSAGE = (
    "Ссылка обновлена: https://github.com/octocat/Hello-World. "
    "Обновление по ссылке https://github.com/octocat/Hello-World!\n"
    "События:\n"
    "- issue создано octocat в 2026-04-20 12:00:00+00:00\n"
    " Название issue: test-title\n"
    "  Предпросмотр: test-body"
)

BOT_TOKEN = "123456:TESTTOKEN"  # noqa: S105


async def _verify_telegram_message_once(
    bot_token: str,
    chat_id: int,
    text: str,
) -> None:
    payload = {
        "httpRequest": {
            "method": "POST",
            "path": f"/bot{bot_token}/sendMessage",
            "body": {
                "type": "JSON",
                "json": {
                    "chat_id": chat_id,
                    "text": text,
                },
                "matchType": "ONLY_MATCHING_FIELDS",
            },
        },
        "times": {
            "atLeast": 1,
        },
    }

    async with httpx.AsyncClient() as client:
        response = await client.put(
            f"{MOCK_TELEGRAM_URL}/mockserver/verify",
            json=payload,
            timeout=5.0,
        )
        response.raise_for_status()


async def verify_telegram_message(
    bot_token: str,
    chat_id: int,
    text: str,
) -> None:
    """Проверяет, что телеграм получил сообщение с нужными данными."""
    deadline = asyncio.get_running_loop().time() + VERIFY_TIMEOUT_SECONDS
    last_error: Exception | None = None

    while asyncio.get_running_loop().time() < deadline:
        try:
            await _verify_telegram_message_once(
                bot_token=bot_token,
                chat_id=chat_id,
                text=text,
            )
        except httpx.HTTPError as error:
            last_error = error
            await asyncio.sleep(VERIFY_RETRY_SECONDS)
        else:
            return

    pytest.fail(
        "Telegram не получил ожидаемое сообщение за "
        f"{VERIFY_TIMEOUT_SECONDS} сек. Последняя ошибка: {last_error}"
    )


@pytest.mark.scrapper_kafka_bot
@pytest.mark.asyncio
async def test_happy_path(setup_db_and_mocks: LinkDTO) -> None:
    """Проверяет взаимодействие бота и скрапера через кафку."""
    link_dto = setup_db_and_mocks
    await verify_telegram_message(
        bot_token=BOT_TOKEN,
        chat_id=link_dto.chat_id,
        text=EXPECTED_TELEGRAM_MESSAGE,
    )
