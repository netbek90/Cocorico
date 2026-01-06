"""
Физический движок для расчета влияния ветра, волн и течений
"""

import numpy as np
import math
from typing import Tuple, Optional, Dict
from dataclasses import dataclass
from enum import Enum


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


class PhysicsEngine:
    """Движок физических расчетов"""

    @staticmethod
    def calculate_relative_wind(ship_speed_knots: float,
                                ship_heading_deg: float,
                                true_wind_speed_knots: float,
                                true_wind_direction_deg: float) -> Tuple[float, float]:
        """
        Рассчитывает кажущийся ветер (относительно судна)

        Args:
            ship_speed_knots: скорость судна (узлы)
            ship_heading_deg: курс судна (градусы от севера)
            true_wind_speed_knots: истинная скорость ветра (узлы)
            true_wind_direction_deg: истинное направление ветра (градусы от севера)

        Returns:
            (apparent_wind_speed_knots, apparent_wind_direction_deg)
        """
        # Конвертация в м/с
        ship_speed_mps = ship_speed_knots * 0.514444
        true_wind_speed_mps = true_wind_speed_knots * 0.514444

        # Вектор судна
        ship_heading_rad = math.radians(ship_heading_deg)
        ship_vector = np.array([
            ship_speed_mps * math.sin(ship_heading_rad),  # Восток
            ship_speed_mps * math.cos(ship_heading_rad)  # Север
        ])

        # Вектор истинного ветра
        true_wind_dir_rad = math.radians(true_wind_direction_deg)
        true_wind_vector = np.array([
            true_wind_speed_mps * math.sin(true_wind_dir_rad),  # Восток
            true_wind_speed_mps * math.cos(true_wind_dir_rad)  # Север
        ])

        # Кажущийся ветер = истинный ветер - вектор судна
        apparent_wind_vector = true_wind_vector - ship_vector

        # Скорость и направление кажущегося ветра
        apparent_wind_speed_mps = np.linalg.norm(apparent_wind_vector)
        apparent_wind_speed_knots = apparent_wind_speed_mps / 0.514444

        # Направление кажущегося ветра
        if apparent_wind_speed_mps > 0:
            apparent_wind_dir_rad = math.atan2(apparent_wind_vector[0], apparent_wind_vector[1])
            apparent_wind_direction_deg = math.degrees(apparent_wind_dir_rad) % 360
        else:
            apparent_wind_direction_deg = 0

        return apparent_wind_speed_knots, apparent_wind_direction_deg

    @staticmethod
    def calculate_wind_effect(apparent_wind_speed_knots: float,
                              apparent_wind_direction_deg: float,
                              ship_heading_deg: float) -> float:
        """
        Рассчитывает влияние ветра на скорость судна

        Args:
            apparent_wind_speed_knots: кажущаяся скорость ветра (узлы)
            apparent_wind_direction_deg: направление кажущегося ветра (градусы)
            ship_heading_deg: курс судна (градусы)

        Returns:
            Коэффициент влияния ветра (-1 до 1):
              -1: сильный встречный ветер
               0: нейтральный
               1: сильный попутный ветер
        """
        # Разница между курсом и направлением ветра
        angle_diff = (apparent_wind_direction_deg - ship_heading_deg) % 360

        # Преобразуем в диапазон -180 до 180
        if angle_diff > 180:
            angle_diff -= 360

        # Нормализуем угол к диапазону -1 до 1
        # 0° (попутный ветер) -> 1, 180° (встречный) -> -1
        angle_factor = math.cos(math.radians(angle_diff))

        # Масштабируем по скорости ветра (сильный ветер влияет больше)
        wind_strength = min(apparent_wind_speed_knots / 30.0, 1.0)  # Макс. 30 узлов

        return angle_factor * wind_strength

    @staticmethod
    def calculate_wave_effect(wave_height_m: float,
                              wave_direction_deg: float,
                              ship_heading_deg: float,
                              ship_length_m: float) -> float:
        """
        Рассчитывает влияние волн на скорость судна

        Args:
            wave_height_m: высота волны (м)
            wave_direction_deg: направление волн (градусы)
            ship_heading_deg: курс судна (градусы)
            ship_length_m: длина судна (м)

        Returns:
            Коэффициент влияния волн (-1 до 1):
              -1: сильное противодействие (встречные волны)
               0: нейтральный
               1: сильное содействие (попутные волны)
        """
        if wave_height_m == 0:
            return 0.0

        # Относительное направление волн
        angle_diff = (wave_direction_deg - ship_heading_deg) % 360
        if angle_diff > 180:
            angle_diff -= 360

        # Коэффициент направления
        # 0° (попутные волны) -> 1, 180° (встречные) -> -1
        direction_factor = math.cos(math.radians(angle_diff))

        # Коэффициент высоты волны относительно длины судна
        height_ratio = wave_height_m / ship_length_m

        if height_ratio < 0.02:
            height_factor = 0.1  # Незначительное влияние
        elif height_ratio < 0.05:
            height_factor = 0.3
        elif height_ratio < 0.1:
            height_factor = 0.6
        elif height_ratio < 0.15:
            height_factor = 0.8
        else:
            height_factor = 1.0

        return direction_factor * height_factor

    @staticmethod
    def calculate_current_effect(current_speed_knots: float,
                                 current_direction_deg: float,
                                 ship_heading_deg: float) -> float:
        """
        Рассчитывает влияние течения на скорость судна

        Args:
            current_speed_knots: скорость течения (узлы)
            current_direction_deg: направление течения (градусы)
            ship_heading_deg: курс судна (градусы)

        Returns:
            Влияние течения в м/с (положительное - попутное)
        """
        # Разница между направлением течения и курсом
        angle_diff = (current_direction_deg - ship_heading_deg) % 360
        if angle_diff > 180:
            angle_diff -= 360

        # Проекция течения на направление движения
        current_speed_mps = current_speed_knots * 0.514444
        projection = current_speed_mps * math.cos(math.radians(angle_diff))

        return projection  # м/с

    @staticmethod
    def calculate_route_time(distance_km: float,
                             effective_speed_knots: float) -> float:
        """
        Рассчитывает время прохождения маршрута

        Args:
            distance_km: расстояние в км
            effective_speed_knots: эффективная скорость в узлах

        Returns:
            Время в часах
        """
        if effective_speed_knots <= 0:
            return float('inf')

        # Конвертируем скорость в км/ч
        speed_kph = effective_speed_knots * 1.852  # 1 узел = 1.852 км/ч

        return distance_km / speed_kph

    @staticmethod
    def generate_random_weather(lat: float, lon: float,
                                season: str = "summer") -> WeatherConditions:
        """
        Генерирует случайные погодные условия для точки

        Args:
            lat, lon: координаты
            season: сезон (summer, winter, spring, autumn)

        Returns:
            WeatherConditions object
        """
        # Базовые параметры в зависимости от широты и сезона
        lat_abs = abs(lat)

        # Ветер
        if lat_abs < 30:  # Тропики
            wind_speed = np.random.uniform(5, 20)
            if season == "summer":
                wind_speed += np.random.uniform(0, 10)  # Летние муссоны
        elif lat_abs < 60:  # Умеренные широты
            wind_speed = np.random.uniform(10, 30)
            if season == "winter":
                wind_speed += np.random.uniform(0, 15)  # Зимние штормы
        else:  # Полярные регионы
            wind_speed = np.random.uniform(15, 40)

        # Волны (зависит от ветра)
        wave_height = wind_speed * np.random.uniform(0.1, 0.3)

        # Течения
        if lat_abs < 30:
            current_speed = np.random.uniform(0.5, 3.0)  # Сильные течения в тропиках
        else:
            current_speed = np.random.uniform(0.1, 1.5)

        # Случайные направления
        wind_direction = np.random.uniform(0, 360)
        wave_direction = (wind_direction + np.random.uniform(-30, 30)) % 360

        # Течения имеют более устойчивые направления
        if lon < 0:  # Западное полушарие
            current_direction = np.random.uniform(0, 180)  # Преобладание на север/восток
        else:
            current_direction = np.random.uniform(180, 360)  # Преобладание на юг/запад

        return WeatherConditions(
            wind_speed_knots=wind_speed,
            wind_direction_deg=wind_direction,
            wave_height_m=wave_height,
            wave_direction_deg=wave_direction,
            current_speed_knots=current_speed,
            current_direction_deg=current_direction
        )