"""
Физический движок для расчета влияния ветра, волн и течений
"""

import numpy as np
import math
from typing import Tuple, Dict, List, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta



@dataclass
class WeatherConditions:
    """Погодные условия в точке"""
    wind_speed_knots: float  # Скорость ветра (узлы)
    wind_direction_deg: float  # Направление ветра (градусы от севера)
    wave_height_m: float  # Высота волны (м)
    wave_direction_deg: float  # Направление волн (градусы от севера)
    current_speed_knots: float  # Скорость течения (узлы)
    current_direction_deg: float  # Направление течения (градусы от севера)

    def __post_init__(self):
        """Нормализация углов"""
        self.wind_direction_deg = self.wind_direction_deg % 360
        self.wave_direction_deg = self.wave_direction_deg % 360
        self.current_direction_deg = self.current_direction_deg % 360

    @property
    def wind_vector(self) -> Tuple[float, float]:
        """Вектор ветра (север, восток) в м/с"""
        speed_mps = self.wind_speed_knots * 0.514444
        angle_rad = math.radians(self.wind_direction_deg)
        return (
            speed_mps * math.cos(angle_rad),  # Северная компонента
            speed_mps * math.sin(angle_rad)  # Восточная компонента
        )

    @property
    def current_vector(self) -> Tuple[float, float]:
        """Вектор течения (север, восток) в м/с"""
        speed_mps = self.current_speed_knots * 0.514444
        angle_rad = math.radians(self.current_direction_deg)
        return (
            speed_mps * math.cos(angle_rad),  # Северная компонента
            speed_mps * math.sin(angle_rad)  # Восточная компонента
        )


@dataclass
class WeatherInterval:
    """Погодные условия на временном интервале"""
    start_time: datetime
    end_time: datetime
    wind_speed_knots: float  # Скорость ветра
    wind_direction_deg: float  # Направление ветра
    wave_height_m: float  # Высота волны
    wave_direction_deg: float  # Направление волн
    current_speed_knots: float  # Скорость течения
    current_direction_deg: float  # Направление течения

    @property
    def duration_hours(self) -> float:
        """Длительность интервала в часах"""
        return (self.end_time - self.start_time).total_seconds() / 3600

    def get_conditions_at(self, time_offset_hours: float = 0) -> Dict[str, float]:
        """Возвращает условия с возможным случайным изменением"""
        # Можно добавить случайные колебания в пределах интервала
        return {
            'wind_speed': self.wind_speed_knots,
            'wind_direction': self.wind_direction_deg,
            'wave_height': self.wave_height_m,
            'wave_direction': self.wave_direction_deg,
            'current_speed': self.current_speed_knots,
            'current_direction': self.current_direction_deg
        }


class WeatherForecast:
    """Прогноз погоды на несколько интервалов"""

    def __init__(self, start_time: datetime, interval_hours: float = 4.0):
        self.start_time = start_time
        self.interval_hours = interval_hours
        self.intervals: List[WeatherInterval] = []
        self._generate_forecast()

    def _generate_forecast(self, num_intervals: int = 24):
        """Генерация прогноза на сутки (6 интервалов по 4 часа)"""
        current_time = self.start_time

        for i in range(num_intervals):
            end_time = current_time + timedelta(hours=self.interval_hours)

            # Генерация случайных условий
            # Можно сделать более сложную модель
            wind_speed = np.random.uniform(5, 25)
            wind_direction = np.random.uniform(0, 360)

            wave_height = wind_speed * np.random.uniform(0.1, 0.3)
            wave_direction = (wind_direction + np.random.uniform(-30, 30)) % 360

            current_speed = np.random.uniform(0.5, 3.0)
            current_direction = np.random.uniform(0, 360)

            interval = WeatherInterval(
                start_time=current_time,
                end_time=end_time,
                wind_speed_knots=wind_speed,
                wind_direction_deg=wind_direction,
                wave_height_m=wave_height,
                wave_direction_deg=wave_direction,
                current_speed_knots=current_speed,
                current_direction_deg=current_direction
            )

            self.intervals.append(interval)
            current_time = end_time

    def get_interval_at(self, time: datetime) -> Optional[WeatherInterval]:
        """Возвращает интервал для заданного времени"""
        for interval in self.intervals:
            if interval.start_time <= time < interval.end_time:
                return interval
        return None

    def get_conditions_at(self, time: datetime) -> Optional[Dict[str, float]]:
        """Возвращает условия в заданное время"""
        interval = self.get_interval_at(time)
        if interval:
            # Время внутри интервала (от 0 до 1)
            time_offset = (time - interval.start_time).total_seconds() / 3600
            return interval.get_conditions_at(time_offset)
        return None


class PhysicsEngine:
    """Движок физических расчетов с учетом времени"""

    @staticmethod
    def calculate_wind_effect(wind_speed_knots: float,
                              wind_direction_deg: float,
                              ship_course_deg: float) -> float:
        """
        Рассчитывает влияние ветра на скорость судна

        Returns:
            Коэффициент от -1 (сильный встречный) до 1 (сильный попутный)
        """
        # Разница между направлением ветра и курсом
        angle_diff = (wind_direction_deg - ship_course_deg) % 360
        if angle_diff > 180:
            angle_diff = 360 - angle_diff

        # Коэффициент направления: 0° (попутный) -> 1, 180° (встречный) -> -1
        direction_factor = math.cos(math.radians(angle_diff))

        # Влияние силы ветра
        wind_strength = min(wind_speed_knots / 30.0, 1.0)  # Макс 30 узлов

        return direction_factor * wind_strength * 0.3  # Максимум ±30% влияния

    @staticmethod
    def calculate_wave_effect(wave_height_m: float,
                              wave_direction_deg: float,
                              ship_course_deg: float,
                              ship_length_m: float) -> float:
        """
        Рассчитывает влияние волн на скорость судна
        """
        if wave_height_m == 0:
            return 0.0

        # Относительное направление волн
        angle_diff = (wave_direction_deg - ship_course_deg) % 360
        if angle_diff > 180:
            angle_diff = 360 - angle_diff

        # Коэффициент направления
        direction_factor = math.cos(math.radians(angle_diff))

        # Влияние высоты волны
        height_ratio = wave_height_m / ship_length_m

        if height_ratio < 0.02:
            height_factor = 0.1
        elif height_ratio < 0.05:
            height_factor = 0.3
        elif height_ratio < 0.1:
            height_factor = 0.6
        elif height_ratio < 0.15:
            height_factor = 0.8
        else:
            height_factor = 1.0

        return direction_factor * height_factor * 0.2  # Максимум ±20% влияния

    @staticmethod
    def calculate_current_effect(current_speed_knots: float,
                                 current_direction_deg: float,
                                 ship_course_deg: float) -> float:
        """
        Рассчитывает влияние течения на скорость судна

        Returns:
            Влияние в узлах (положительное - попутное)
        """
        # Разница между направлением течения и курсом
        angle_diff = (current_direction_deg - ship_course_deg) % 360
        if angle_diff > 180:
            angle_diff = 360 - angle_diff

        # Проекция течения на направление движения
        projection = current_speed_knots * math.cos(math.radians(angle_diff))

        return projection  # В узлах

    @staticmethod
    def calculate_course(lat1: float, lon1: float,
                         lat2: float, lon2: float) -> float:
        """
        Рассчитывает курс от точки 1 к точке 2 (градусы от севера)
        """
        lat1_rad = math.radians(lat1)
        lon1_rad = math.radians(lon1)
        lat2_rad = math.radians(lat2)
        lon2_rad = math.radians(lon2)

        dlon = lon2_rad - lon1_rad

        x = math.sin(dlon) * math.cos(lat2_rad)
        y = (math.cos(lat1_rad) * math.sin(lat2_rad) -
             math.sin(lat1_rad) * math.cos(lat2_rad) * math.cos(dlon))

        course_rad = math.atan2(x, y)
        course_deg = math.degrees(course_rad)

        return (course_deg + 360) % 360

    @staticmethod
    def calculate_distance(lat1: float, lon1: float,
                           lat2: float, lon2: float) -> float:
        """Расстояние по ортодромии в км"""
        lat1_rad = math.radians(lat1)
        lon1_rad = math.radians(lon1)
        lat2_rad = math.radians(lat2)
        lon2_rad = math.radians(lon2)

        dlat = lat2_rad - lat1_rad
        dlon = lon2_rad - lon1_rad

        a = (math.sin(dlat / 2) ** 2 +
             math.cos(lat1_rad) * math.cos(lat2_rad) *
             math.sin(dlon / 2) ** 2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

        return 6371.0 * c