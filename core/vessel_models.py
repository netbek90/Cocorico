"""
Модели судов и их характеристики
"""

from dataclasses import dataclass
from enum import Enum
from typing import Dict, Optional, List
import numpy as np


class VesselType(Enum):
    """Типы судов"""
    GOVNOVOZ = "govnovoz"
    CONTAINER = "container"  # Контейнеровоз
    TANKER = "tanker"  # Нефтяной танкер
    BULK_CARRIER = "bulk"  # Балкер
    RORO = "roro"  #
    FISHING = "fishing"  # Рыболовное судно
    SAILING = "sailing"  # Парусная яхта
    YACHT = "yacht"  # Яхта
    CRUISE = "cruise"  # Круизный лайнер


@dataclass
class Vessel:
    """Базовая модель судна"""
    name: str
    vessel_type: VesselType
    max_speed_knots: float  # Максимальная скорость (узлы)
    cruising_speed_knots: float  # Крейсерская скорость (узлы)
    length_m: float  # Длина (м)
    beam_m: float  # Ширина (м)
    draft_m: float  # Осадка (м)
    displacement_ton: float  # Водоизмещение (тонн)

    # Коэффициенты влияния ветра и волн
    wind_resistance_factor: float = 0.5  # 0-1, влияние ветра
    wave_resistance_factor: float = 0.7  # 0-1, влияние волн
    current_factor: float = 1.0  # Влияние течений

    def __post_init__(self):
        """Проверка и нормализация параметров"""
        assert self.max_speed_knots >= self.cruising_speed_knots, \
            "Крейсерская скорость не может превышать максимальную"
        assert 0 <= self.wind_resistance_factor <= 1, \
            "Коэффициент сопротивления ветру должен быть от 0 до 1"
        assert 0 <= self.wave_resistance_factor <= 1, \
            "Коэффициент сопротивления волнам должен быть от 0 до 1"

    def speed_knots_to_mps(self, speed_knots: float) -> float:
        """Конвертация узлов в м/с"""
        return speed_knots * 0.514444

    def speed_mps_to_knots(self, speed_mps: float) -> float:
        """Конвертация м/с в узлы"""
        return speed_mps / 0.514444

    @property
    def max_speed_mps(self) -> float:
        """Максимальная скорость в м/с"""
        return self.speed_knots_to_mps(self.max_speed_knots)

    @property
    def cruising_speed_mps(self) -> float:
        """Крейсерская скорость в м/с"""
        return self.speed_knots_to_mps(self.cruising_speed_knots)

    def get_effective_speed(self,
                            base_speed_knots: float,
                            wind_effect: float = 0.0,
                            wave_effect: float = 0.0,
                            current_effect: float = 0.0) -> float:
        """
        Рассчитывает эффективную скорость с учетом внешних факторов

        Args:
            base_speed_knots: базовая скорость (узлы)
            wind_effect: влияние ветра (-1 до 1, где -1 встречный, 1 попутный)
            wave_effect: влияние волн (-1 до 1, где -1 против волн, 1 по волнам)
            current_effect: влияние течения (м/с, положительное - попутное)

        Returns:
            Эффективная скорость в узлах
        """
        base_speed_mps = self.speed_knots_to_mps(base_speed_knots)

        # Влияние ветра
        wind_impact = wind_effect * self.wind_resistance_factor * 0.2 * base_speed_mps

        # Влияние волн
        wave_impact = wave_effect * self.wave_resistance_factor * 0.15 * base_speed_mps

        # Влияние течения
        current_impact = current_effect * self.current_factor

        # Итоговая скорость
        effective_speed_mps = base_speed_mps + wind_impact + wave_impact + current_impact

        # Ограничение максимальной и минимальной скоростей
        min_speed_mps = 0.1 * base_speed_mps  # Не менее 10% от базовой
        max_speed_mps = self.max_speed_mps

        effective_speed_mps = max(min_speed_mps, min(effective_speed_mps, max_speed_mps))

        return self.speed_mps_to_knots(effective_speed_mps)


# Предопределенные типы судов
VESSEL_PRESETS: Dict[str, Vessel] = {
    "fast_container": Vessel(
        name="Быстрый контейнеровоз",
        vessel_type=VesselType.CONTAINER,
        max_speed_knots=25.0,
        cruising_speed_knots=20.0,
        length_m=300.0,
        beam_m=40.0,
        draft_m=12.5,
        displacement_ton=50000,
        wind_resistance_factor=0.6,
        wave_resistance_factor=0.8,
        current_factor=1.0
    ),
    "govnovoz": Vessel(
        name="general",
        vessel_type=VesselType.GOVNOVOZ,
        max_speed_knots=12.0,
        cruising_speed_knots=10.0,
        length_m=100.0,
        beam_m=20.0,
        draft_m=6.0,
        displacement_ton=6000,
        wind_resistance_factor=0.8,
        wave_resistance_factor=0.9,
        current_factor=0.9
    ),
    "tanker": Vessel(
        name="Нефтяной танкер",
        vessel_type=VesselType.TANKER,
        max_speed_knots=18.0,
        cruising_speed_knots=14.0,
        length_m=330.0,
        beam_m=60.0,
        draft_m=20.0,
        displacement_ton=300000,
        wind_resistance_factor=0.7,
        wave_resistance_factor=0.9,
        current_factor=0.8
    ),
    "fishing_boat": Vessel(
        name="Рыболовное судно",
        vessel_type=VesselType.FISHING,
        max_speed_knots=15.0,
        cruising_speed_knots=10.0,
        length_m=50.0,
        beam_m=10.0,
        draft_m=4.0,
        displacement_ton=500,
        wind_resistance_factor=0.8,
        wave_resistance_factor=0.6,
        current_factor=1.2
    ),
    "sailing_yacht": Vessel(
        name="Парусная яхта",
        vessel_type=VesselType.SAILING,
        max_speed_knots=12.0,
        cruising_speed_knots=8.0,
        length_m=20.0,
        beam_m=5.0,
        draft_m=3.0,
        displacement_ton=15,
        wind_resistance_factor=1.0,  # Сильно зависит от ветра
        wave_resistance_factor=0.4,
        current_factor=1.5
    ),
    "test_vessel": Vessel(
        name="Тестовое судно",
        vessel_type=VesselType.YACHT,
        max_speed_knots=15.0,
        cruising_speed_knots=10.0,
        length_m=30.0,
        beam_m=7.0,
        draft_m=2.5,
        displacement_ton=100,
        wind_resistance_factor=0.5,
        wave_resistance_factor=0.5,
        current_factor=1.0
    )
}