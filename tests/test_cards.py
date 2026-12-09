from bot.models import Application
from bot.services.cards import admin_card


def test_admin_card_contains_answers_and_fits_photo_caption() -> None:
    application = Application(
        id=42,
        user_id=123456,
        username="example",
        full_name="Тестовый Пользователь",
        source="instagram",
        result_type="deform",
        answers=["A", "B", "C", "D", "A", "B", "C", "D"],
    )
    card = admin_card(application, "сегодня до 18:00")
    assert "Заявка #42" in card
    assert "Источник: instagram" in card
    assert "8. строгое, напряжённое" in card
    assert len(card) <= 1024
