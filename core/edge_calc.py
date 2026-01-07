"""
Калькулятор весов ребер графа с учетом судна и погодных условий
"""

import numpy as np
import math
from typing import Dict, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta

from core.vessel_models import Vessel
from core.physics_engine import PhysicsEngine, WeatherForecast, WeatherInterval, WeatherConditions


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


"""
Калькулятор весов ребер с учетом времени и расхода топлива
"""


#NEW!

@dataclass
class EdgeCost:
    """Стоимость прохождения ребра"""
    time_hours: float  # Время прохождения (часы)
    fuel_consumed: float  # Расход топлива (тонны)
    total_cost: float  # Общая стоимость
    effective_speed_knots: float  # Эффективная скорость
    base_speed_knots: float  # Базовая скорость (выбранная)

    def __repr__(self):
        return (f"EdgeCost(time={self.time_hours:.2f}h, "
                f"fuel={self.fuel_consumed:.3f}t, "
                f"cost={self.total_cost:.1f})")


class TimeAwareEdgeCalculator:
    """
    Калькулятор ребер с учетом времени и прогноза погоды
    Оптимизирует скорость на каждом участке для минимизации времени и расхода
    """

    def __init__(self, vessel: Vessel, weather_forecast: WeatherForecast):
        self.vessel = vessel
        self.weather_forecast = weather_forecast
        self.physics = PhysicsEngine()

        # Коэффициенты оптимизации
        self.time_weight = 1.0  # Вес времени в целевой функции
        self.fuel_weight = 1.0  # Вес топлива в целевой функции

        # Кэш расчетов
        self._cache: Dict[Tuple, EdgeCost] = {}

    def calculate_edge_cost(self,
                            start_lat: float, start_lon: float,
                            end_lat: float, end_lon: float,
                            start_time: datetime,
                            base_speed_knots: Optional[float] = None) -> EdgeCost:
        """
        Рассчитывает стоимость прохождения ребра

        Args:
            start_lat, start_lon: начальная точка
            end_lat, end_lon: конечная точка
            start_time: время старта
            base_speed_knots: базовая скорость (если None - оптимизируется)

        Returns:
            EdgeCost object
        """
        # Проверяем кэш
        cache_key = (start_lat, start_lon, end_lat, end_lon,
                     start_time, base_speed_knots)
        if cache_key in self._cache:
            return self._cache[cache_key]

        # Рассчитываем расстояние и курс
        distance_km = self.physics.calculate_distance(start_lat, start_lon,
                                                      end_lat, end_lon)
        course_deg = self.physics.calculate_course(start_lat, start_lon,
                                                   end_lat, end_lon)

        # Оптимизируем скорость, если не задана
        if base_speed_knots is None:
            base_speed_knots = self._optimize_speed(distance_km, course_deg,
                                                    start_time)

        # Рассчитываем эффективную скорость с учетом погоды
        effective_speed = self._calculate_effective_speed(
            base_speed_knots, course_deg, start_time, distance_km
        )

        # Рассчитываем стоимость
        cost_info = self.vessel.calculate_travel_cost(
            distance_km, effective_speed, base_speed_knots
        )

        # Создаем объект стоимости
        edge_cost = EdgeCost(
            time_hours=cost_info['time_hours'],
            fuel_consumed=cost_info['fuel_consumed'],
            total_cost=cost_info['total_cost'] * self.time_weight +
                       cost_info['fuel_consumed'] * self.fuel_weight * 500,
            effective_speed_knots=effective_speed,
            base_speed_knots=base_speed_knots
        )

        # Кэшируем результат
        self._cache[cache_key] = edge_cost

        return edge_cost

    def _optimize_speed(self, distance_km: float, course_deg: float,
                        start_time: datetime) -> float:
        """
        Оптимизирует скорость для минимизации времени и расхода топлива
        """
        # Доступные скорости для оптимизации
        speeds_to_test = [8.0, 9.0, 10.0, 11.0, 12.0]
        best_speed = self.vessel.base_speed_knots
        best_cost = float('inf')

        for speed in speeds_to_test:
            # Рассчитываем эффективную скорость
            effective_speed = self._calculate_effective_speed(
                speed, course_deg, start_time, distance_km
            )

            # Рассчитываем стоимость
            cost_info = self.vessel.calculate_travel_cost(
                distance_km, effective_speed, speed
            )

            # Целевая функция: время + топливо
            total_cost = (cost_info['time_hours'] * self.time_weight * 1000 +
                          cost_info['fuel_consumed'] * self.fuel_weight * 500)

            if total_cost < best_cost:
                best_cost = total_cost
                best_speed = speed

        return best_speed

    def _calculate_effective_speed(self, base_speed_knots: float,
                                   course_deg: float, start_time: datetime,
                                   distance_km: float) -> float:
        """
        Рассчитывает эффективную скорость с учетом меняющейся погоды
        """
        # Оцениваем время прохождения (предварительно)
        estimated_time_hours = distance_km / (base_speed_knots * 1.852)
        end_time = start_time + timedelta(hours=estimated_time_hours)

        # Разбиваем путь на временные интервалы
        time_intervals = self._split_time_interval(start_time, end_time)

        total_effective_distance = 0
        current_time = start_time

        for interval_start, interval_end in time_intervals:
            # Продолжительность интервала
            interval_duration = (interval_end - interval_start).total_seconds() / 3600

            # Условия в середине интервала
            mid_time = interval_start + timedelta(hours=interval_duration / 2)
            conditions = self.weather_forecast.get_conditions_at(mid_time)

            if conditions:
                # Рассчитываем влияние факторов
                wind_effect = self.physics.calculate_wind_effect(
                    conditions['wind_speed'],
                    conditions['wind_direction'],
                    course_deg
                )

                wave_effect = self.physics.calculate_wave_effect(
                    conditions['wave_height'],
                    conditions['wave_direction'],
                    course_deg,
                    self.vessel.length_m
                )

                current_effect = self.physics.calculate_current_effect(
                    conditions['current_speed'],
                    conditions['current_direction'],
                    course_deg
                )

                # Эффективная скорость на интервале
                interval_speed = self.vessel.calculate_effective_speed(
                    base_speed_knots,
                    wind_effect,
                    wave_effect,
                    current_effect
                )

                # Расстояние, пройденное на этом интервале
                interval_distance = interval_speed * 1.852 * interval_duration
                total_effective_distance += interval_distance
            else:
                # Если нет прогноза, используем базовую скорость
                interval_distance = base_speed_knots * 1.852 * interval_duration
                total_effective_distance += interval_distance

            current_time = interval_end

        # Средняя эффективная скорость
        if estimated_time_hours > 0:
            return total_effective_distance / (estimated_time_hours * 1.852)
        else:
            return base_speed_knots

    def _split_time_interval(self, start_time: datetime,
                             end_time: datetime) -> list:
        """
        Разбивает временной интервал на части по границам прогноза погоды
        """
        intervals = []
        current_time = start_time

        while current_time < end_time:
            # Находим текущий интервал прогноза
            current_interval = self.weather_forecast.get_interval_at(current_time)

            if current_interval:
                # Интервал закончится раньше, чем наш участок или раньше конца прогноза
                interval_end = min(current_interval.end_time, end_time)
                intervals.append((current_time, interval_end))
                current_time = interval_end
            else:
                # Если нет прогноза, используем весь оставшийся интервал
                intervals.append((current_time, end_time))
                break

        return intervals

    def set_optimization_weights(self, time_weight: float = 1.0,
                                 fuel_weight: float = 1.0):
        """Устанавливает веса для оптимизации"""
        self.time_weight = time_weight
        self.fuel_weight = fuel_weight
        self._cache.clear()  # Очищаем кэш при изменении весов