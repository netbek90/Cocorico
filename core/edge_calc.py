"""
Калькулятор весов ребер графа с учетом судна и погодных условий
"""

import numpy as np
import math
from typing import Tuple, Dict, Optional
from dataclasses import dataclass

from core.vessel_models import Vessel
from core.physics_engine import PhysicsEngine, WeatherConditions


@dataclass
class EdgeWeight:
    """Вес ребра графа"""
    distance_km: float  # Геодезическое расстояние
    time_hours: float  # Время прохождения (часы)
    effective_speed_knots: float  # Эффективная скорость
    wind_effect: float  # Влияние ветра (-1 до 1)
    wave_effect: float  # Влияние волн (-1 до 1)
    current_effect_mps: float  # Влияние течения (м/с)

    def __repr__(self):
        return (f"EdgeWeight(distance={self.distance_km:.1f}km, "
                f"time={self.time_hours:.1f}h, "
                f"speed={self.effective_speed_knots:.1f}kt)")


class EdgeCalculator:
    """Калькулятор весов ребер графа"""

    def __init__(self, vessel: Vessel):
        """
        Args:
            vessel: судно для расчета
        """
        self.vessel = vessel
        self.physics = PhysicsEngine()

    def calculate_edge_weight(self,
                              start_lat: float, start_lon: float,
                              end_lat: float, end_lon: float,
                              start_weather: WeatherConditions,
                              end_weather: WeatherConditions) -> EdgeWeight:
        """
        Рассчитывает вес ребра между двумя точками

        Args:
            start_lat, start_lon: начальная точка
            end_lat, end_lon: конечная точка
            start_weather: погодные условия в начальной точке
            end_weather: погодные условия в конечной точке

        Returns:
            EdgeWeight object
        """
        # 1. Рассчитываем расстояние
        distance_km = self._calculate_distance(start_lat, start_lon, end_lat, end_lon)

        # 2. Рассчитываем курс (направление движения)
        course_deg = self._calculate_course(start_lat, start_lon, end_lat, end_lon)

        # 3. Интерполируем погодные условия вдоль ребра
        avg_weather = self._interpolate_weather(start_weather, end_weather)

        # 4. Рассчитываем влияние факторов
        wind_effect = self._calculate_wind_effect(course_deg, avg_weather)
        wave_effect = self._calculate_wave_effect(course_deg, avg_weather)
        current_effect = self._calculate_current_effect(course_deg, avg_weather)

        # 5. Рассчитываем эффективную скорость
        effective_speed = self.vessel.get_effective_speed(
            base_speed_knots=self.vessel.cruising_speed_knots,
            wind_effect=wind_effect,
            wave_effect=wave_effect,
            current_effect=current_effect
        )

        # 6. Рассчитываем время прохождения
        time_hours = self.physics.calculate_route_time(distance_km, effective_speed)

        return EdgeWeight(
            distance_km=distance_km,
            time_hours=time_hours,
            effective_speed_knots=effective_speed,
            wind_effect=wind_effect,
            wave_effect=wave_effect,
            current_effect_mps=current_effect
        )

    def _calculate_distance(self, lat1: float, lon1: float,
                            lat2: float, lon2: float) -> float:
        """Расстояние по ортодромии (км)"""
        # Формула гаверсинусов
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

        return 6371.0 * c  # Радиус Земли в км

    def _calculate_course(self, lat1: float, lon1: float,
                          lat2: float, lon2: float) -> float:
        """Рассчитывает начальный курс (градусы от севера)"""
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

    def _interpolate_weather(self, weather1: WeatherConditions,
                             weather2: WeatherConditions) -> WeatherConditions:
        """Интерполяция погодных условий между двумя точками"""
        return WeatherConditions(
            wind_speed_knots=(weather1.wind_speed_knots + weather2.wind_speed_knots) / 2,
            wind_direction_deg=self._interpolate_angle(
                weather1.wind_direction_deg, weather2.wind_direction_deg
            ),
            wave_height_m=(weather1.wave_height_m + weather2.wave_height_m) / 2,
            wave_direction_deg=self._interpolate_angle(
                weather1.wave_direction_deg, weather2.wave_direction_deg
            ),
            current_speed_knots=(weather1.current_speed_knots + weather2.current_speed_knots) / 2,
            current_direction_deg=self._interpolate_angle(
                weather1.current_direction_deg, weather2.current_direction_deg
            )
        )

    def _interpolate_angle(self, angle1: float, angle2: float) -> float:
        """Интерполяция углов с учетом круговой природы"""
        # Разница углов
        diff = (angle2 - angle1) % 360
        if diff > 180:
            diff -= 360

        # Интерполяция
        result = (angle1 + diff / 2) % 360
        return result

    def _calculate_wind_effect(self, course_deg: float,
                               weather: WeatherConditions) -> float:
        """Рассчитывает влияние ветра"""
        # Рассчитываем кажущийся ветер
        apparent_wind_speed, apparent_wind_dir = self.physics.calculate_relative_wind(
            ship_speed_knots=self.vessel.cruising_speed_knots,
            ship_heading_deg=course_deg,
            true_wind_speed_knots=weather.wind_speed_knots,
            true_wind_direction_deg=weather.wind_direction_deg
        )

        # Влияние ветра на скорость
        return self.physics.calculate_wind_effect(
            apparent_wind_speed_knots=apparent_wind_speed,
            apparent_wind_direction_deg=apparent_wind_dir,
            ship_heading_deg=course_deg
        )

    def _calculate_wave_effect(self, course_deg: float,
                               weather: WeatherConditions) -> float:
        """Рассчитывает влияние волн"""
        return self.physics.calculate_wave_effect(
            wave_height_m=weather.wave_height_m,
            wave_direction_deg=weather.wave_direction_deg,
            ship_heading_deg=course_deg,
            ship_length_m=self.vessel.length_m
        )

    def _calculate_current_effect(self, course_deg: float,
                                  weather: WeatherConditions) -> float:
        """Рассчитывает влияние течения (м/с)"""
        return self.physics.calculate_current_effect(
            current_speed_knots=weather.current_speed_knots,
            current_direction_deg=weather.current_direction_deg,
            ship_heading_deg=course_deg
        )

    def calculate_batch_weights(self, edges: list) -> Dict[Tuple[int, int], EdgeWeight]:
        """
        Пакетный расчет весов для нескольких ребер

        Args:
            edges: список кортежей (node_id1, node_id2, lat1, lon1, lat2, lon2, weather1, weather2)

        Returns:
            Словарь {(node_id1, node_id2): EdgeWeight}
        """
        weights = {}

        for edge in edges:
            node_id1, node_id2, lat1, lon1, lat2, lon2, weather1, weather2 = edge

            weight = self.calculate_edge_weight(
                start_lat=lat1, start_lon=lon1,
                end_lat=lat2, end_lon=lon2,
                start_weather=weather1,
                end_weather=weather2
            )

            weights[(node_id1, node_id2)] = weight

        return weights