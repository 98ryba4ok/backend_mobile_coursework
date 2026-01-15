from typing import Tuple


class HASBLEDCalculator:
    """Service for calculating HAS-BLED score"""

    @staticmethod
    def calculate(factors: dict) -> Tuple[int, str, str]:
        """
        Calculate HAS-BLED score and risk level

        Args:
            factors: Dictionary with boolean values for each factor

        Returns:
            Tuple[int, str, str]: (score, risk_level, risk_percentage)
        """
        score = 0

        # Count all positive factors
        if factors.get('hypertension', False):
            score += 1
        if factors.get('abnormal_renal', False):
            score += 1
        if factors.get('abnormal_liver', False):
            score += 1
        if factors.get('stroke', False):
            score += 1
        if factors.get('bleeding', False):
            score += 1
        if factors.get('labile_inr', False):
            score += 1
        if factors.get('elderly', False):
            score += 1
        if factors.get('drugs', False):
            score += 1
        if factors.get('alcohol', False):
            score += 1

        # Determine risk level and percentage
        if score == 0:
            risk_level = "low"
            risk_percentage = "0.9-3.4%"
        elif score in [1, 2]:
            risk_level = "moderate"
            risk_percentage = "4.1-9.1%"
        else:  # score >= 3
            risk_level = "high"
            risk_percentage = ">10%"

        return score, risk_level, risk_percentage

    @staticmethod
    def get_interpretation(score: int, risk_level: str) -> str:
        """
        Get interpretation of the result

        Args:
            score: HAS-BLED score
            risk_level: Risk level (low, moderate, high)

        Returns:
            str: Interpretation text
        """
        interpretations = {
            "low": (
                "Низкий риск кровотечений. Антикоагулянтная терапия, как правило, безопасна. "
                "Необходим стандартный мониторинг."
            ),
            "moderate": (
                "Умеренный риск кровотечений. Рекомендуется тщательный мониторинг пациента. "
                "Необходимо корректировать модифицируемые факторы риска."
            ),
            "high": (
                "Высокий риск кровотечений. Требуется особая осторожность при назначении "
                "антикоагулянтов. Необходим частый мониторинг и коррекция всех возможных "
                "факторов риска. Рассмотреть альтернативные стратегии."
            ),
        }
        return interpretations.get(risk_level, "Неизвестный уровень риска")
