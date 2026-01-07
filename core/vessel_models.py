"""
Модели судов и их характеристики
"""

from dataclasses import dataclass
from enum import Enum
from typing import Dict, Optional, List
import numpy as np


class VesselType(Enum):
    """Типы судов"""
    CONTAINER = "container"  # Контейнеровоз
    TANKER = "tanker"  # Нефтяной танкер
    BULK_CARRIER = "bulk"  # Балкер
    FISHING = "fishing"  # Рыболовное судно


@dataclass
class Vessel:
    """Модель судна с расходом топлива"""
    name: str
    vessel_type: VesselType
    base_speed_knots: float = 10.0  # Базовая скорость (узлы)
    max_speed_knots: float = 12.0  # Максимальная скорость (узлы)
    min_speed_knots: float = 8.0  # Минимальная скорость (узлы)
    length_m: float = 100.0  # Длина (м)
    beam_m: float = 20.0  # Ширина (м)
    draft_m: float = 8.0  # Осадка (м)

    # Коэффициенты влияния
    wind_sensitivity: float = 0.5  # Чувствительность к ветру
    wave_sensitivity: float = 0.7  # Чувствительность к волнам
    current_sensitivity: float = 1.0  # Чувствительность к течениям

    def __post_init__(self):
        """Проверка и инициализация"""
        assert self.min_speed_knots <= self.base_speed_knots <= self.max_speed_knots
        self._init_fuel_consumption()

    def _init_fuel_consumption(self):
        """Инициализация таблицы расхода топлива"""
        # Таблица расхода: скорость (узлы) -> расход (тонн/час)
        # Линейная интерполяция между точками
        self.fuel_consumption = {
            8.0: 0.14,  # 8 узлов -> 0.14 т/ч
            10.0: 0.18,  # 10 узлов -> 0.18 т/ч
            12.0: 0.27  # 12 узлов -> 0.27 т/ч
        }

    def get_fuel_consumption(self, speed_knots: float) -> float:
        """
        Возвращает расход топлива для заданной скорости

        Args:
            speed_knots: скорость в узлах

        Returns:
            Расход топлива в тоннах в час
        """
        # Ограничиваем скорость допустимым диапазоном
        speed = max(self.min_speed_knots, min(speed_knots, self.max_speed_knots))

        # Находим ближайшие точки для интерполяции
        speeds = sorted(self.fuel_consumption.keys())

        if speed <= speeds[0]:
            return self.fuel_consumption[speeds[0]]
        if speed >= speeds[-1]:
            return self.fuel_consumption[speeds[-1]]

        # Линейная интерполяция
        for i in range(len(speeds) - 1):
            if speeds[i] <= speed <= speeds[i + 1]:
                t = (speed - speeds[i]) / (speeds[i + 1] - speeds[i])
                fuel1 = self.fuel_consumption[speeds[i]]
                fuel2 = self.fuel_consumption[speeds[i + 1]]
                return fuel1 + t * (fuel2 - fuel1)

        return self.fuel_consumption[10.0]  # По умолчанию

    def calculate_effective_speed(self,
                                  base_speed_knots: float,
                                  wind_effect: float = 0.0,
                                  wave_effect: float = 0.0,
                                  current_effect_knots: float = 0.0) -> float:
        """
        Рассчитывает эффективную скорость с учетом внешних факторов

        Args:
            base_speed_knots: базовая скорость (узлы)
            wind_effect: влияние ветра (-1 до 1, где -1 встречный, 1 попутный)
            wave_effect: влияние волн (-1 до 1, где -1 против волн, 1 по волнам)
            current_effect_knots: влияние течения (узлы, положительное - попутное)

        Returns:
            Эффективная скорость в узлах
        """
        # Общее влияние внешних факторов
        total_effect = (
                wind_effect * self.wind_sensitivity * 0.2 * base_speed_knots +
                wave_effect * self.wave_sensitivity * 0.15 * base_speed_knots +
                current_effect_knots * self.current_sensitivity
        )

        # Эффективная скорость
        effective_speed = base_speed_knots + total_effect

        # Ограничения
        min_effective = self.min_speed_knots * 0.5  # Не менее 50% от минимальной
        max_effective = self.max_speed_knots * 1.5  # Не более 150% от максимальной

        return max(min_effective, min(effective_speed, max_effective))

    def calculate_travel_cost(self,
                              distance_km: float,
                              effective_speed_knots: float,
                              base_speed_knots: Optional[float] = None) -> Dict[str, float]:
        """
        Рассчитывает стоимость прохождения участка

        Args:
            distance_km: расстояние в км
            effective_speed_knots: эффективная скорость в узлах
            base_speed_knots: базовая скорость для расчета расхода (если None - используем effective_speed)

        Returns:
            Словарь с time_hours, fuel_consumed, total_cost
        """
        if base_speed_knots is None:
            base_speed_knots = effective_speed_knots

        # Время в часах
        speed_kph = effective_speed_knots * 1.852  # Конвертация в км/ч
        time_hours = distance_km / speed_kph if speed_kph > 0 else float('inf')

        # Расход топлива
        fuel_rate = self.get_fuel_consumption(base_speed_knots)
        fuel_consumed = fuel_rate * time_hours

        # Стоимость (время + топливо)
        # Коэффициенты можно настраивать
        time_cost = time_hours * 1000  # 1000 у.е. за час
        fuel_cost = fuel_consumed * 500  # 500 у.е. за тонну
        total_cost = time_cost + fuel_cost

        return {
            'time_hours': time_hours,
            'fuel_consumed': fuel_consumed,
            'total_cost': total_cost,
            'effective_speed_knots': effective_speed_knots,
            'fuel_rate': fuel_rate
        }


# Предопределенные типы судов
VESSEL_PRESETS = {
    "govnovoz": Vessel(
        name="govnovoz",
        vessel_type=VesselType.BULK_CARRIER,
        base_speed_knots=10.0,
        max_speed_knots=12.0,
        min_speed_knots=6.0,
        length_m=200.0,
        wind_sensitivity=0.7,
        wave_sensitivity=0.8,
        current_sensitivity=0.9
    ),
    "fast_cargo": Vessel(
        name="container",
        vessel_type=VesselType.CONTAINER,
        base_speed_knots=12.0,
        max_speed_knots=15.0,
        min_speed_knots=10.0,
        length_m=180.0,
        wind_sensitivity=0.6,
        wave_sensitivity=0.8,
        current_sensitivity=1.0
    ),
    "fishing_vessel": Vessel(
        name="Рыболовное судно",
        vessel_type=VesselType.FISHING,
        base_speed_knots=8.0,
        max_speed_knots=10.0,
        min_speed_knots=6.0,
        length_m=50.0,
        wind_sensitivity=0.8,
        wave_sensitivity=0.9,
        current_sensitivity=1.2
    )
}
