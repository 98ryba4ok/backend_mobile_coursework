import logging
from django.conf import settings

logger = logging.getLogger(__name__)


class GigaChatService:
    """Service for generating HAS-BLED interpretations using GigaChat API"""

    FACTOR_DESCRIPTIONS = {
        'hypertension': 'Артериальная гипертензия (систолическое АД > 160 мм рт.ст.)',
        'abnormal_renal': 'Нарушение функции почек (диализ, трансплантация, креатинин ≥200 мкмоль/л)',
        'abnormal_liver': 'Нарушение функции печени (цирроз, билирубин >2x, АСТ/АЛТ >3x нормы)',
        'stroke': 'Инсульт в анамнезе',
        'bleeding': 'Кровотечение в анамнезе или предрасположенность к кровотечениям',
        'labile_inr': 'Лабильное МНО (время в терапевтическом диапазоне <60%)',
        'elderly': 'Возраст старше 65 лет',
        'drugs': 'Приём антиагрегантов или НПВС',
        'alcohol': 'Злоупотребление алкоголем (≥8 порций в неделю)',
    }

    def __init__(self):
        self.credentials = settings.GIGACHAT_CREDENTIALS
        self.client = None

    def _get_client(self):
        """Lazy initialization of GigaChat client"""
        if self.client is None and self.credentials:
            try:
                from gigachat import GigaChat
                self.client = GigaChat(
                    credentials=self.credentials,
                    scope="GIGACHAT_API_PERS",
                    model="GigaChat",
                    verify_ssl_certs=False,
                )
            except Exception as e:
                logger.error(f"Failed to initialize GigaChat client: {e}")
                self.client = None
        return self.client

    def generate_interpretation(self, factors: dict, score: int, risk_level: str, risk_percentage: str) -> str:
        """
        Generate detailed interpretation using GigaChat API

        Args:
            factors: Dictionary of HAS-BLED factors (boolean values)
            score: Total HAS-BLED score
            risk_level: Risk level (low, moderate, high)
            risk_percentage: Risk percentage string

        Returns:
            Detailed interpretation text
        """
        client = self._get_client()

        if not client:
            return self._get_fallback_interpretation(factors, score, risk_level)

        # Build list of positive factors
        positive_factors = [
            self.FACTOR_DESCRIPTIONS[key]
            for key, value in factors.items()
            if value and key in self.FACTOR_DESCRIPTIONS
        ]

        factors_text = "\n".join(f"- {f}" for f in positive_factors) if positive_factors else "Факторы риска отсутствуют"

        risk_level_ru = {
            'low': 'низкий',
            'moderate': 'умеренный',
            'high': 'высокий'
        }.get(risk_level, risk_level)

        prompt = f"""Ты — медицинский консультант. Пациенту рассчитан балл по шкале HAS-BLED для оценки риска кровотечений при антикоагулянтной терапии.

Результаты:
- Балл HAS-BLED: {score} из 9
- Уровень риска: {risk_level_ru}
- Вероятность кровотечения: {risk_percentage} в год

Выявленные факторы риска:
{factors_text}

Напиши краткую (3-5 предложений) персонализированную интерпретацию результатов для врача. Укажи:
1. Что означает данный балл
2. На какие выявленные факторы обратить внимание
3. Общие рекомендации по мониторингу пациента

Отвечай на русском языке, профессиональным медицинским языком."""

        try:
            response = client.chat(prompt)
            interpretation = response.choices[0].message.content
            return interpretation.strip()
        except Exception as e:
            logger.error(f"GigaChat API error: {e}")
            return self._get_fallback_interpretation(factors, score, risk_level)

    def _get_fallback_interpretation(self, factors: dict, score: int, risk_level: str) -> str:
        """Fallback interpretation when GigaChat is unavailable"""
        positive_factors = [
            self.FACTOR_DESCRIPTIONS[key]
            for key, value in factors.items()
            if value and key in self.FACTOR_DESCRIPTIONS
        ]

        interpretations = {
            "low": (
                f"Балл HAS-BLED: {score}. Низкий риск кровотечений. "
                "Антикоагулянтная терапия, как правило, безопасна. "
                "Рекомендуется стандартный мониторинг состояния пациента."
            ),
            "moderate": (
                f"Балл HAS-BLED: {score}. Умеренный риск кровотечений. "
                "Рекомендуется тщательный мониторинг пациента и коррекция "
                "модифицируемых факторов риска."
            ),
            "high": (
                f"Балл HAS-BLED: {score}. Высокий риск кровотечений. "
                "Требуется особая осторожность при назначении антикоагулянтов. "
                "Необходим частый мониторинг и коррекция всех возможных факторов риска."
            ),
        }

        base_text = interpretations.get(risk_level, f"Балл HAS-BLED: {score}.")

        if positive_factors:
            factors_text = " Выявленные факторы риска: " + "; ".join(positive_factors) + "."
            return base_text + factors_text

        return base_text


gigachat_service = GigaChatService()
