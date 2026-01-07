"""
строит граф в заданном регионе, с разрешением 0.2 градуса
в идеале сделоть на весь мир с маской суши - сложнее маршруты
"""

import numpy as np
from typing import List, Tuple, Dict, Optional
import math
from dataclasses import dataclass
import heapq
import time
from datetime import datetime, timedelta

from core.edge_calc import EdgeCalculator, EdgeWeight
from core.physics_engine import WeatherConditions, PhysicsEngine, WeatherForecast
from core.vessel_models import Vessel
from core.edge_calc import TimeAwareEdgeCalculator, EdgeCost

@dataclass
class OceanNode:
    """Узел графа океана с погодными условиями"""
    id: int
    lat: float
    lon: float
    weather: Optional[WeatherConditions] = None
    is_land: bool = False  # Флаг суши (можно использовать для препятствий)

    def __post_init__(self):
        self.lat_rad = math.radians(self.lat)
        self.lon_rad = math.radians(self.lon)

    def distance_to(self, other: 'OceanNode') -> float:
        """Расстояние до другого узла (км)"""
        # Формула гаверсинусов
        dlat = other.lat_rad - self.lat_rad
        dlon = other.lon_rad - self.lon_rad

        a = (math.sin(dlat / 2) ** 2 +
             math.cos(self.lat_rad) * math.cos(other.lat_rad) *
             math.sin(dlon / 2) ** 2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

        return 6371.0 * c

    def __repr__(self):
        return f"Node{self.id}({self.lat:.2f}°, {self.lon:.2f}°)"


class Node:
    """to be revieved"""
    id: int
    lat: float
    lon: float

    def distance_orthodromic(self, other: 'Node') -> float:
        """Ортодромическое расстояние (по большому кругу) - ИСПРАВЛЕННАЯ ФОРМУЛА"""
        # Конвертируем в радианы
        lat1 = math.radians(self.lat)
        lon1 = math.radians(self.lon)
        lat2 = math.radians(other.lat)
        lon2 = math.radians(other.lon)

        # Разницы
        dlat = lat2 - lat1
        dlon = lon2 - lon1

        # Формула гаверсинусов
        a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2

        # Защита от ошибок округления
        if a < 0:
            a = 0
        if a > 1:
            a = 1

        c = 2 * math.asin(math.sqrt(a))

        # Радиус Земли в км
        R = 6371.0
        return R * c

    def distance_loxodromic(self, other: 'Node') -> float:
        """
        Локсодромическое расстояние (по линии постоянного курса)
        Для двух точек на одной широте это просто расстояние по параллели
        """
        # Если точки на одной широте
        if abs(self.lat - other.lat) < 0.0001:
            R = 6371.0  # Радиус Земли в км
            # Разница долгот (в радианах)
            delta_lon = math.radians(abs(self.lon - other.lon))
            if delta_lon > math.pi:
                delta_lon = 2 * math.pi - delta_lon

            # Радиус параллели на данной широте
            r = R * math.cos(math.radians(self.lat))

            # Расстояние по параллели
            return abs(r * delta_lon)
        else:
            # Для точек на разных широтах используем более сложную формулу
            return self._loxodromic_distance_complex(other)

    def _loxodromic_distance_complex(self, other: 'Node') -> float:
        """Локсодромическое расстояние для точек на разных широтах"""
        R = 6371.0  # Радиус Земли в км

        lat1 = math.radians(self.lat)
        lat2 = math.radians(other.lat)
        lon1 = math.radians(self.lon)
        lon2 = math.radians(other.lon)

        # Разница долгот
        delta_lon = lon2 - lon1
        if abs(delta_lon) > math.pi:
            if delta_lon > 0:
                delta_lon = -(2 * math.pi - delta_lon)
            else:
                delta_lon = 2 * math.pi + delta_lon

        # Если точки на одном меридиане, локсодромия = ортодромия
        if abs(delta_lon) < 0.0001:
            return R * abs(lat2 - lat1)

        # Вычисляем меркаторские широты
        y1 = math.log(math.tan(math.pi / 4 + lat1 / 2))
        y2 = math.log(math.tan(math.pi / 4 + lat2 / 2))

        # Угол локсодромии
        course = math.atan2(delta_lon, y2 - y1)

        # Расстояние локсодромии
        return R * abs(lat2 - lat1) / abs(math.cos(course))

    def distance_to(self, other: 'Node') -> float:
        """Алиас для ортодромического расстояния"""
        return self.distance_orthodromic(other)

    def __repr__(self):
        return f"Node{self.id}({self.lat:.2f}°, {self.lon:.2f}°)"

class SimpleGridGraph:
    """Простой граф на основе сетки"""

    def __init__(self,
                 lat_min: float = 25.0,
                 lat_max: float = 35.0,
                 lon_min: float = -55.0,
                 lon_max: float = -45.0,
                 resolution: float = 0.2):
        """
        Создает регулярную сетку узлов

        Args:
            lat_min, lat_max: границы по широте
            lon_min, lon_max: границы по долготе
            resolution: шаг сетки в градусах
        """
        print(f"Создание графа...")
        print(f"Область: {lat_min}°-{lat_max}° с.ш., {lon_min}°-{lon_max}° в.д.")
        print(f"Разрешение: {resolution}°")

        # Проверяем корректность входных данных
        if lat_min >= lat_max:
            raise ValueError(f"lat_min ({lat_min}) должен быть меньше lat_max ({lat_max})")
        if lon_min >= lon_max:
            raise ValueError(f"lon_min ({lon_min}) должен быть меньше lon_max ({lon_max})")
        if resolution <= 0:
            raise ValueError(f"resolution ({resolution}) должен быть положительным")

        self.lat_min = lat_min
        self.lat_max = lat_max
        self.lon_min = lon_min
        self.lon_max = lon_max
        self.resolution = resolution

        # Вычисляем размеры сетки (округляем вверх)
        self.lat_size = int(np.ceil((lat_max - lat_min) / resolution)) + 1
        self.lon_size = int(np.ceil((lon_max - lon_min) / resolution)) + 1

        # Корректируем максимальные значения, чтобы они точно соответствовали сетке
        self.lat_max_corrected = lat_min + (self.lat_size - 1) * resolution
        self.lon_max_corrected = lon_min + (self.lon_size - 1) * resolution

        print(f"Сетка: {self.lat_size}×{self.lon_size} = {self.lat_size * self.lon_size} узлов")
        print(f"Фактические границы: {self.lat_min:.2f}°-{self.lat_max_corrected:.2f}° с.ш., "
              f"{self.lon_min:.2f}°-{self.lon_max_corrected:.2f}° в.д.")

        # Структуры данных
        self.nodes: List[Node] = []
        self.node_grid: np.ndarray = np.full((self.lat_size, self.lon_size), -1, dtype=int)
        self.adjacency: Dict[int, List[Tuple[int, float]]] = {}  # (сосед, расстояние)

        self._build_graph()

    def _build_graph(self) -> None:
        """Строит узлы и связи"""
        start_time = time.time()

        # 1. Создаем узлы
        print("\nСоздание узлов...")
        node_id = 0
        for i in range(self.lat_size):
            lat = self.lat_min + i * self.resolution
            for j in range(self.lon_size):
                lon = self.lon_min + j * self.resolution

                # Проверяем, что координаты в допустимом диапазоне
                if lon > 180:
                    lon -= 360
                elif lon < -180:
                    lon += 360

                node = Node(id=node_id, lat=lat, lon=lon)
                self.nodes.append(node)
                self.node_grid[i, j] = node_id
                self.adjacency[node_id] = []
                node_id += 1

        node_count = len(self.nodes)
        print(f"Создано {node_count} узлов")

        # 2. Создаем ребра (8-связность)
        print("Создание ребер...")
        directions = [
            (0, 1), (1, 0), (0, -1), (-1, 0),  # E, N, W, S
            (1, 1), (1, -1), (-1, 1), (-1, -1)  # NE, NW, SE, SW
        ]

        edge_count = 0
        for i in range(self.lat_size):
            for j in range(self.lon_size):
                node_id = self.node_grid[i, j]

                for di, dj in directions:
                    ni, nj = i + di, j + dj

                    if 0 <= ni < self.lat_size and 0 <= nj < self.lon_size:
                        neighbor_id = self.node_grid[ni, nj]
                        distance = self.nodes[node_id].distance_to(self.nodes[neighbor_id])

                        # Проверяем, что расстояние положительное
                        if distance > 0:
                            self.adjacency[node_id].append((neighbor_id, distance))
                            edge_count += 1

        print(f"Создано {edge_count} направленных ребер (фактически {edge_count // 2} неориентированных)")
        print(f"Время построения: {time.time() - start_time:.3f} сек")

        # Проверяем, что все узлы имеют соседей
        isolated_nodes = 0
        for node_id, neighbors in self.adjacency.items():
            if len(neighbors) == 0:
                isolated_nodes += 1

        if isolated_nodes > 0:
            print(f"ВНИМАНИЕ: {isolated_nodes} узлов изолированы (не имеют соседей)")

    def get_node_at(self, lat: float, lon: float) -> Optional[Node]:
        """Возвращает узел по координатам"""
        # Проверяем границы
        if lat < self.lat_min or lat > self.lat_max_corrected:
            return None
        if lon < self.lon_min or lon > self.lon_max_corrected:
            return None

        i = int(round((lat - self.lat_min) / self.resolution))
        j = int(round((lon - self.lon_min) / self.resolution))

        # Корректируем граничные случаи
        i = max(0, min(i, self.lat_size - 1))
        j = max(0, min(j, self.lon_size - 1))

        node_id = self.node_grid[i, j]
        return self.nodes[node_id] if node_id != -1 else None

    def get_node_by_index(self, i: int, j: int) -> Optional[Node]:
        """Получает узел по индексам сетки"""
        if 0 <= i < self.lat_size and 0 <= j < self.lon_size:
            node_id = self.node_grid[i, j]
            return self.nodes[node_id] if node_id != -1 else None
        return None

    def find_shortest_path(self, start_lat: float, start_lon: float,
                           end_lat: float, end_lon: float) -> List[Node]:
        """
        Находит кратчайший путь между двумя точками (Дейкстра)
        """
        print(f"\nПоиск пути: ({start_lat:.4f}, {start_lon:.4f}) -> ({end_lat:.4f}, {end_lon:.4f})")

        # Находим узлы
        start_node = self.get_node_at(start_lat, start_lon)
        end_node = self.get_node_at(end_lat, end_lon)

        if not start_node:
            print(f"ОШИБКА: Стартовая точка ({start_lat}, {start_lon}) вне области графа")
            print(f"Допустимая область: {self.lat_min:.2f}°-{self.lat_max_corrected:.2f}° с.ш., "
                  f"{self.lon_min:.2f}°-{self.lon_max_corrected:.2f}° в.д.")
            return []

        if not end_node:
            print(f"ОШИБКА: Конечная точка ({end_lat}, {end_lon}) вне области графа")
            print(f"Допустимая область: {self.lat_min:.2f}°-{self.lat_max_corrected:.2f}° с.ш., "
                  f"{self.lon_min:.2f}°-{self.lon_max_corrected:.2f}° в.д.")
            return []

        print(f"Старт: {start_node}")
        print(f"Финиш: {end_node}")

        if start_node.id == end_node.id:
            print("Старт и финиш совпадают!")
            return [start_node]

        start_time = time.time()

        # Алгоритм Дейкстры
        distances = {node.id: float('inf') for node in self.nodes}
        predecessors = {node.id: None for node in self.nodes}
        distances[start_node.id] = 0

        pq = [(0, start_node.id)]
        visited = set()

        while pq:
            current_dist, current_id = heapq.heappop(pq)

            if current_id in visited:
                continue

            visited.add(current_id)

            # Если достигли цели
            if current_id == end_node.id:
                break

            # Проверяем соседей
            for neighbor_id, weight in self.adjacency[current_id]:
                if neighbor_id in visited:
                    continue

                new_dist = current_dist + weight
                if new_dist < distances[neighbor_id]:
                    distances[neighbor_id] = new_dist
                    predecessors[neighbor_id] = current_id
                    heapq.heappush(pq, (new_dist, neighbor_id))

        # Восстанавливаем путь
        path_ids = []
        current = end_node.id

        while current is not None:
            path_ids.append(current)
            current = predecessors[current]

        path_ids.reverse()

        if not path_ids or path_ids[0] != start_node.id:
            print("Путь не найден! Возможно, граф несвязный.")
            return []

        path = [self.nodes[node_id] for node_id in path_ids]

        # Рассчитываем общее расстояние
        total_distance = 0
        for i in range(len(path) - 1):
            total_distance += path[i].distance_to(path[i + 1])

        print(f"Найден путь из {len(path)} узлов")
        print(f"Длина пути: {total_distance:.2f} км")
        print(f"Прямое расстояние: {start_node.distance_to(end_node):.2f} км")
        print(f"Время поиска: {time.time() - start_time:.4f} сек")

        return path

    def check_connectivity(self) -> bool:
        """
        Проверяет, является ли граф связным
        Возвращает True если все узлы достижимы из первого узла
        """
        if not self.nodes:
            return False

        # BFS для проверки связности
        start_id = 0
        visited = set()
        queue = [start_id]

        while queue:
            current_id = queue.pop(0)
            if current_id in visited:
                continue

            visited.add(current_id)

            for neighbor_id, _ in self.adjacency[current_id]:
                if neighbor_id not in visited:
                    queue.append(neighbor_id)

        is_connected = len(visited) == len(self.nodes)

        print(f"\nПроверка связности:")
        print(f"  Всего узлов: {len(self.nodes)}")
        print(f"  Посещено узлов: {len(visited)}")
        print(f"  Изолированных узлов: {len(self.nodes) - len(visited)}")
        print(f"  Граф связен: {'ДА' if is_connected else 'НЕТ'}")

        return is_connected

    def print_statistics(self):
        """Выводит статистику графа"""
        print("\n" + "=" * 60)
        print("СТАТИСТИКА ГРАФА")
        print("=" * 60)
        print(f"Область:           {self.lat_min:.2f}° - {self.lat_max_corrected:.2f}° с.ш.")
        print(f"                   {self.lon_min:.2f}° - {self.lon_max_corrected:.2f}° в.д.")
        print(f"Разрешение:        {self.resolution}° (~{self.resolution * 111:.1f} км)")
        print(f"Узлов:             {len(self.nodes):,}")

        # Подсчет ребер
        total_edges = sum(len(neighbors) for neighbors in self.adjacency.values())
        print(f"Ребер:             {total_edges:,}")
        print(f"Средняя степень:   {total_edges / len(self.nodes):.1f}")

        # Проверяем минимальное и максимальное расстояние между соседями
        min_dist = float('inf')
        max_dist = 0
        for node_id, neighbors in self.adjacency.items():
            for neighbor_id, dist in neighbors:
                if dist < min_dist:
                    min_dist = dist
                if dist > max_dist:
                    max_dist = dist

        print(f"Мин. расстояние:   {min_dist:.2f} км")
        print(f"Макс. расстояние:  {max_dist:.2f} км")
        print("=" * 60)


class DynamicOceanGraph:
    """Динамический граф океана с учетом погодных условий"""

    def __init__(self,
                 lat_min: float = 25.0,
                 lat_max: float = 35.0,
                 lon_min: float = -55.0,
                 lon_max: float = -45.0,
                 resolution: float = 0.2):
        """
        Создает граф океана

        Args:
            lat_min, lat_max: границы по широте
            lon_min, lon_max: границы по долготе
            resolution: шаг сетки (градусы)
        """
        print(f"Создание динамического графа...")
        print(f"Область: {lat_min}°-{lat_max}° с.ш., {lon_min}°-{lon_max}° в.д.")
        print(f"Разрешение: {resolution}°")

        self.lat_min = lat_min
        self.lat_max = lat_max
        self.lon_min = lon_min
        self.lon_max = lon_max
        self.resolution = resolution

        # Размеры сетки
        self.lat_size = int((lat_max - lat_min) / resolution) + 1
        self.lon_size = int((lon_max - lon_min) / resolution) + 1

        print(f"Сетка: {self.lat_size}×{self.lon_size} = {self.lat_size * self.lon_size} узлов")

        # Структуры данных
        self.nodes: List[OceanNode] = []
        self.node_grid: np.ndarray = np.full((self.lat_size, self.lon_size), -1, dtype=int)
        self.adjacency: Dict[int, List[int]] = {}  # Только связи, без весов
        self.weather_grid: Dict[int, WeatherConditions] = {}  # Погода в узлах

        # Для быстрого поиска
        self.node_id_to_grid: Dict[int, Tuple[int, int]] = {}

        # Веса ребер (зависят от судна)
        self.edge_weights: Dict[Tuple[int, int], EdgeWeight] = {}

        self._build_base_graph()
        self._generate_random_weather()

    def _build_base_graph(self):
        """Строит базовую структуру графа (узлы и связи)"""
        print("\nСоздание базовой структуры графа...")
        start_time = time.time()

        node_id = 0
        for i in range(self.lat_size):
            lat = self.lat_min + i * self.resolution
            for j in range(self.lon_size):
                lon = self.lon_min + j * self.resolution

                # Создаем узел (пока без погоды)
                node = OceanNode(
                    id=node_id,
                    lat=lat,
                    lon=lon,
                    weather=None,
                    is_land=False  # Пока считаем всю область водной
                )

                self.nodes.append(node)
                self.node_grid[i, j] = node_id
                self.adjacency[node_id] = []
                self.node_id_to_grid[node_id] = (i, j)
                node_id += 1

        print(f"Создано {len(self.nodes)} узлов")

        # Создаем связи (8-связность)
        directions = [
            (0, 1), (1, 0), (0, -1), (-1, 0),  # E, N, W, S
            (1, 1), (1, -1), (-1, 1), (-1, -1)  # NE, NW, SE, SW
        ]

        edge_count = 0
        for i in range(self.lat_size):
            for j in range(self.lon_size):
                node_id = self.node_grid[i, j]

                for di, dj in directions:
                    ni, nj = i + di, j + dj

                    if 0 <= ni < self.lat_size and 0 <= nj < self.lon_size:
                        neighbor_id = self.node_grid[ni, nj]
                        self.adjacency[node_id].append(neighbor_id)
                        edge_count += 1

        print(f"Создано {edge_count} направленных ребер")
        print(f"Время построения: {time.time() - start_time:.2f} сек")

    def _generate_random_weather(self, season: str = "summer"):
        """Генерирует случайные погодные условия для всех узлов"""
        print("\nГенерация случайных погодных условий...")

        physics = PhysicsEngine()

        for node in self.nodes:
            weather = physics.generate_random_weather(
                lat=node.lat,
                lon=node.lon,
                season=season
            )
            node.weather = weather
            self.weather_grid[node.id] = weather

        print(f"Погодные условия сгенерированы для {len(self.nodes)} узлов")

    def update_weather(self, weather_updates: Dict[int, WeatherConditions]):
        """Обновляет погодные условия в указанных узлах"""
        for node_id, weather in weather_updates.items():
            if node_id < len(self.nodes):
                self.nodes[node_id].weather = weather
                self.weather_grid[node_id] = weather

    def calculate_edge_weights(self, vessel: Vessel):
        """
        Рассчитывает веса всех ребер для заданного судна

        Args:
            vessel: судно для расчета
        """
        print(f"\nРасчет весов ребер для судна: {vessel.name}")
        start_time = time.time()

        edge_calculator = EdgeCalculator(vessel)
        edges_to_calculate = []

        # Подготавливаем данные для пакетного расчета
        for node_id, neighbors in self.adjacency.items():
            node = self.nodes[node_id]

            for neighbor_id in neighbors:
                neighbor = self.nodes[neighbor_id]

                edges_to_calculate.append((
                    node_id, neighbor_id,
                    node.lat, node.lon,
                    neighbor.lat, neighbor.lon,
                    node.weather, neighbor.weather
                ))

        # Пакетный расчет
        self.edge_weights = edge_calculator.calculate_batch_weights(edges_to_calculate)

        print(f"Рассчитано весов для {len(self.edge_weights)} ребер")
        print(f"Время расчета: {time.time() - start_time:.2f} сек")

        # Статистика
        self._print_weight_statistics()

    def _print_weight_statistics(self):
        """Выводит статистику по весам ребер"""
        if not self.edge_weights:
            return

        times = [w.time_hours for w in self.edge_weights.values()]
        speeds = [w.effective_speed_knots for w in self.edge_weights.values()]

        print("\nСтатистика весов ребер:")
        print(f"  Среднее время: {np.mean(times):.3f} ч")
        print(f"  Мин. время: {np.min(times):.3f} ч")
        print(f"  Макс. время: {np.max(times):.3f} ч")
        print(f"  Средняя скорость: {np.mean(speeds):.1f} узлов")
        print(f"  Мин. скорость: {np.min(speeds):.1f} узлов")
        print(f"  Макс. скорость: {np.max(speeds):.1f} узлов")

    def get_node_at(self, lat: float, lon: float) -> Optional[OceanNode]:
        """Находит узел по координатам"""
        i = int((lat - self.lat_min) / self.resolution)
        j = int((lon - self.lon_min) / self.resolution)

        if 0 <= i < self.lat_size and 0 <= j < self.lon_size:
            node_id = self.node_grid[i, j]
            return self.nodes[node_id] if node_id != -1 else None
        return None

    def get_edge_weight(self, node_id1: int, node_id2: int) -> Optional[EdgeWeight]:
        """Возвращает вес ребра между узлами"""
        return self.edge_weights.get((node_id1, node_id2))

    def find_shortest_path(self, start_lat: float, start_lon: float,
                           end_lat: float, end_lon: float) -> Tuple[List[OceanNode], float]:
        """
        Находит кратчайший путь по времени

        Args:
            start_lat, start_lon: начальная точка
            end_lat, end_lon: конечная точка

        Returns:
            (путь как список узлов, общее время в часах)
        """
        print(f"\nПоиск пути: ({start_lat:.2f}, {start_lon:.2f}) → ({end_lat:.2f}, {end_lon:.2f})")

        # Находим узлы
        start_node = self.get_node_at(start_lat, start_lon)
        end_node = self.get_node_at(end_lat, end_lon)

        if not start_node or not end_node:
            print("Одна из точек вне области графа")
            return [], float('inf')

        print(f"Старт: {start_node}")
        print(f"Финиш: {end_node}")

        start_time = time.time()

        # Алгоритм Дейкстры с учетом времени
        distances = {node.id: float('inf') for node in self.nodes}
        predecessors = {node.id: None for node in self.nodes}
        distances[start_node.id] = 0

        pq = [(0, start_node.id)]  # (время, node_id)
        visited = set()

        while pq:
            current_time, current_id = heapq.heappop(pq)

            if current_id in visited:
                continue

            visited.add(current_id)

            # Если достигли цели
            if current_id == end_node.id:
                break

            # Проверяем соседей
            for neighbor_id in self.adjacency[current_id]:
                if neighbor_id in visited:
                    continue

                # Получаем вес ребра (время)
                weight = self.get_edge_weight(current_id, neighbor_id)
                if not weight:
                    continue

                new_time = current_time + weight.time_hours
                if new_time < distances[neighbor_id]:
                    distances[neighbor_id] = new_time
                    predecessors[neighbor_id] = current_id
                    heapq.heappush(pq, (new_time, neighbor_id))

        # Восстанавливаем путь
        path_ids = []
        current = end_node.id

        while current is not None:
            path_ids.append(current)
            current = predecessors[current]

        path_ids.reverse()

        if not path_ids or path_ids[0] != start_node.id:
            print("Путь не найден!")
            return [], float('inf')

        path = [self.nodes[node_id] for node_id in path_ids]
        total_time = distances[end_node.id]

        print(f"Найден путь из {len(path)} узлов")
        print(f"Общее время: {total_time:.2f} ч")
        print(f"Время поиска: {time.time() - start_time:.3f} сек")

        return path, total_time

    def find_path_for_vessel(self, vessel: Vessel,
                             start_lat: float, start_lon: float,
                             end_lat: float, end_lon: float) -> Tuple[List[OceanNode], float]:
        """
        Находит оптимальный путь для конкретного судна

        Args:
            vessel: судно
            start_lat, start_lon: начальная точка
            end_lat, end_lon: конечная точка

        Returns:
            (путь, общее время)
        """
        print(f"\nПоиск пути для судна: {vessel.name}")
        print(f"Скорость судна: {vessel.cruising_speed_knots} узлов")

        # Пересчитываем веса ребер для этого судна
        self.calculate_edge_weights(vessel)

        # Ищем путь
        return self.find_shortest_path(start_lat, start_lon, end_lat, end_lon)

    def compare_vessels(self, vessels: List[Vessel],
                        start_lat: float, start_lon: float,
                        end_lat: float, end_lon: float) -> Dict[str, Tuple[List[OceanNode], float]]:
        """
        Сравнивает маршруты для разных судов

        Returns:
            Словарь {vessel_name: (путь, время)}
        """
        results = {}

        for vessel in vessels:
            print(f"\n{'=' * 60}")
            print(f"СУДНО: {vessel.name}")
            print(f"{'=' * 60}")

            path, time_hours = self.find_path_for_vessel(
                vessel, start_lat, start_lon, end_lat, end_lon
            )

            results[vessel.name] = (path, time_hours)

            if path:
                distance = sum(path[i].distance_to(path[i + 1]) for i in range(len(path) - 1))
                avg_speed = distance / time_hours if time_hours > 0 else 0

                print(f"\nРезультаты для {vessel.name}:")
                print(f"  Узлов в пути: {len(path)}")
                print(f"  Расстояние: {distance:.1f} км")
                print(f"  Время: {time_hours:.1f} ч")
                print(f"  Средняя скорость: {avg_speed:.1f} км/ч ({avg_speed / 1.852:.1f} узлов)")

        return results

    def print_statistics(self):
        """Выводит статистику графа"""
        print("\n" + "=" * 60)
        print("СТАТИСТИКА ДИНАМИЧЕСКОГО ГРАФА")
        print("=" * 60)
        print(f"Область:           {self.lat_min:.1f}° - {self.lat_max:.1f}° с.ш.")
        print(f"                   {self.lon_min:.1f}° - {self.lon_max:.1f}° в.д.")
        print(f"Разрешение:        {self.resolution}° (~{self.resolution * 111:.1f} км)")
        print(f"Узлов:             {len(self.nodes):,}")
        print(f"Ребер:             {sum(len(n) for n in self.adjacency.values()):,}")

        if self.edge_weights:
            avg_time = np.mean([w.time_hours for w in self.edge_weights.values()])
            avg_speed = np.mean([w.effective_speed_knots for w in self.edge_weights.values()])
            print(f"Среднее время ребра: {avg_time:.3f} ч")
            print(f"Средняя скорость:    {avg_speed:.1f} узлов")

        print("=" * 60)

###07.01.2026
@dataclass
class TimeAwareNode:
    """Узел графа с временной информацией"""
    id: int
    lat: float
    lon: float
    arrival_time: Optional[datetime] = None  # Время прибытия в узел

    def __post_init__(self):
        self.lat_rad = math.radians(self.lat)
        self.lon_rad = math.radians(self.lon)

    def distance_to(self, other: 'TimeAwareNode') -> float:
        """Расстояние до другого узла в км"""
        dlat = other.lat_rad - self.lat_rad
        dlon = other.lon_rad - self.lon_rad

        a = (math.sin(dlat / 2) ** 2 +
             math.cos(self.lat_rad) * math.cos(other.lat_rad) *
             math.sin(dlon / 2) ** 2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

        return 6371.0 * c

    def __repr__(self):
        time_str = self.arrival_time.strftime("%H:%M") if self.arrival_time else "N/A"
        return f"Node{self.id}({self.lat:.2f}°, {self.lon:.2f}°, {time_str})"


class TimeOptimizedGraph:
    """Граф с оптимизацией по времени и расходу топлива"""

    def __init__(self,
                 lat_min: float = 25.0,
                 lat_max: float = 35.0,
                 lon_min: float = -55.0,
                 lon_max: float = -45.0,
                 resolution: float = 0.2,
                 start_time: datetime = None):
        """
        Args:
            start_time: время начала маршрута
        """
        print(f"Создание временно-оптимизированного графа...")
        print(f"Область: {lat_min}°-{lat_max}° с.ш., {lon_min}°-{lon_max}° в.д.")
        print(f"Разрешение: {resolution}°")

        self.lat_min = lat_min
        self.lat_max = lat_max
        self.lon_min = lon_min
        self.lon_max = lon_max
        self.resolution = resolution

        # Размеры сетки
        self.lat_size = int((lat_max - lat_min) / resolution) + 1
        self.lon_size = int((lon_max - lon_min) / resolution) + 1

        print(f"Сетка: {self.lat_size}×{self.lon_size} = {self.lat_size * self.lon_size} узлов")

        # Время начала
        self.start_time = start_time or datetime.now()

        # Прогноз погоды
        print("Генерация прогноза погоды...")
        self.weather_forecast = WeatherForecast(self.start_time)
        print(f"Прогноз создан на {len(self.weather_forecast.intervals)} интервалов")

        # Структуры данных
        self.nodes: List[TimeAwareNode] = []
        self.node_grid: np.ndarray = np.full((self.lat_size, self.lon_size), -1, dtype=int)
        self.adjacency: Dict[int, List[int]] = {}
        self.node_id_to_grid: Dict[int, Tuple[int, int]] = {}

        self._build_base_graph()

    def _build_base_graph(self):
        """Строит базовую структуру графа"""
        print("\nСоздание базовой структуры графа...")
        start_time = time.time()

        node_id = 0
        for i in range(self.lat_size):
            lat = self.lat_min + i * self.resolution
            for j in range(self.lon_size):
                lon = self.lon_min + j * self.resolution

                node = TimeAwareNode(
                    id=node_id,
                    lat=lat,
                    lon=lon
                )

                self.nodes.append(node)
                self.node_grid[i, j] = node_id
                self.adjacency[node_id] = []
                self.node_id_to_grid[node_id] = (i, j)
                node_id += 1

        print(f"Создано {len(self.nodes)} узлов")

        # 8-связность
        directions = [
            (0, 1), (1, 0), (0, -1), (-1, 0),  # E, N, W, S
            (1, 1), (1, -1), (-1, 1), (-1, -1)  # NE, NW, SE, SW
        ]

        edge_count = 0
        for i in range(self.lat_size):
            for j in range(self.lon_size):
                node_id = self.node_grid[i, j]

                for di, dj in directions:
                    ni, nj = i + di, j + dj

                    if 0 <= ni < self.lat_size and 0 <= nj < self.lon_size:
                        neighbor_id = self.node_grid[ni, nj]
                        self.adjacency[node_id].append(neighbor_id)
                        edge_count += 1

        print(f"Создано {edge_count} направленных ребер")
        print(f"Время построения: {time.time() - start_time:.2f} сек")

    def find_optimal_route(self,
                           vessel: Vessel,
                           start_lat: float, start_lon: float,
                           end_lat: float, end_lon: float,
                           time_weight: float = 1.0,
                           fuel_weight: float = 1.0,
                           departure_time: Optional[datetime] = None) -> Tuple[List[TimeAwareNode], Dict]:
        """
        Находит оптимальный маршрут с учетом времени и расхода топлива

        Args:
            vessel: судно
            start_lat, start_lon: начальная точка
            end_lat, end_lon: конечная точка
            time_weight: вес времени в целевой функции
            fuel_weight: вес топлива в целевой функции
            departure_time: время отправления

        Returns:
            (путь, статистика)
        """
        print(f"\nПоиск оптимального маршрута для {vessel.name}")
        print(f"Вес времени: {time_weight}, вес топлива: {fuel_weight}")

        # Время отправления
        if departure_time:
            self.start_time = departure_time
            self.weather_forecast = WeatherForecast(self.start_time)

        # Находим узлы
        start_node = self.get_node_at(start_lat, start_lon)
        end_node = self.get_node_at(end_lat, end_lon)

        if not start_node or not end_node:
            print("Одна из точек вне области графа")
            return [], {}

        # Устанавливаем время прибытия в стартовый узел
        start_node.arrival_time = self.start_time

        print(f"Старт: {start_node}")
        print(f"Финиш: {end_node}")
        print(f"Время отправления: {self.start_time}")

        # Создаем калькулятор ребер
        edge_calculator = TimeAwareEdgeCalculator(vessel, self.weather_forecast)
        edge_calculator.set_optimization_weights(time_weight, fuel_weight)

        start_search_time = time.time()

        # Алгоритм A* с временными метками
        # (стоимость, время прибытия, node_id, parent_id, base_speed)
        open_set = [(0, self.start_time, start_node.id, -1, vessel.base_speed_knots)]

        # Для каждого узла храним лучшую достигнутую стоимость и время
        g_score = {node.id: float('inf') for node in self.nodes}
        g_score[start_node.id] = 0

        arrival_times = {start_node.id: self.start_time}
        predecessors = {start_node.id: (-1, vessel.base_speed_knots)}  # (parent_id, speed_used)
        visited = set()

        while open_set:
            current_cost, current_time, current_id, parent_id, current_speed = heapq.heappop(open_set)

            if current_id in visited:
                continue

            visited.add(current_id)

            # Если достигли цели
            if current_id == end_node.id:
                break

            current_node = self.nodes[current_id]
            current_node.arrival_time = current_time

            # Обрабатываем соседей
            for neighbor_id in self.adjacency[current_id]:
                if neighbor_id in visited:
                    continue

                neighbor = self.nodes[neighbor_id]

                # Рассчитываем стоимость перехода
                edge_cost = edge_calculator.calculate_edge_cost(
                    current_node.lat, current_node.lon,
                    neighbor.lat, neighbor.lon,
                    current_time,
                    current_speed  # Используем текущую скорость для оптимизации
                )

                # Время прибытия в соседа
                arrival_time = current_time + timedelta(hours=edge_cost.time_hours)

                # Новая общая стоимость
                tentative_g = g_score[current_id] + edge_cost.total_cost

                # Эвристика (расстояние до цели / максимальная скорость)
                h = self._calculate_heuristic(neighbor, end_node, vessel.max_speed_knots)

                f_score = tentative_g + h

                if tentative_g < g_score[neighbor_id]:
                    g_score[neighbor_id] = tentative_g
                    arrival_times[neighbor_id] = arrival_time
                    predecessors[neighbor_id] = (current_id, edge_cost.base_speed_knots)

                    heapq.heappush(open_set,
                                   (f_score, arrival_time, neighbor_id,
                                    current_id, edge_cost.base_speed_knots))

        # Восстанавливаем путь
        path_nodes = []
        speeds_used = []
        edge_costs = []

        current = end_node.id
        while current != -1:
            node = self.nodes[current]
            parent_id, speed = predecessors.get(current, (-1, vessel.base_speed_knots))

            path_nodes.append(node)
            speeds_used.append(speed)

            if parent_id != -1:
                # Рассчитываем стоимость ребра для статистики
                parent_node = self.nodes[parent_id]
                arrival_time = arrival_times.get(parent_id, self.start_time)

                cost = edge_calculator.calculate_edge_cost(
                    parent_node.lat, parent_node.lon,
                    node.lat, node.lon,
                    arrival_time,
                    speed
                )
                edge_costs.append(cost)

            current = parent_id

        path_nodes.reverse()
        speeds_used.reverse()
        edge_costs.reverse()

        if not path_nodes or path_nodes[0].id != start_node.id:
            print("Путь не найден!")
            return [], {}

        # Расчет статистики
        total_time = sum(cost.time_hours for cost in edge_costs)
        total_fuel = sum(cost.fuel_consumed for cost in edge_costs)

        # ИСПРАВЛЕННЫЙ РАСЧЕТ РАССТОЯНИЯ
        total_distance = sum(path_nodes[i].distance_to(path_nodes[i + 1])
                             for i in range(len(path_nodes) - 1))

        stats = {
            'total_time_hours': total_time,
            'total_fuel_tons': total_fuel,
            'total_distance_km': total_distance,
            'avg_speed_knots': total_distance / (total_time * 1.852) if total_time > 0 else 0,
            'fuel_per_km': total_fuel / total_distance if total_distance > 0 else 0,
            'arrival_time': arrival_times.get(end_node.id),
            'num_nodes': len(path_nodes),
            'search_time_seconds': time.time() - start_search_time,
            'edge_costs': edge_costs  # Добавляем для отладки
        }

        print(f"\n✓ Маршрут найден!")
        print(f"  Узлов: {len(path_nodes)}")
        print(f"  Общее время: {total_time:.2f} ч")
        print(f"  Расход топлива: {total_fuel:.3f} т")
        print(f"  Расстояние: {total_distance:.1f} км")
        print(f"  Средняя скорость: {stats['avg_speed_knots']:.1f} узлов")
        print(f"  Время прибытия: {stats['arrival_time']}")
        print(f"  Время поиска: {stats['search_time_seconds']:.3f} сек")


        # Расчет статистики
        total_time = sum(cost.time_hours for cost in edge_costs)
        total_fuel = sum(cost.fuel_consumed for cost in edge_costs)

        # ИСПРАВЛЕННЫЙ РАСЧЕТ РАССТОЯНИЯ
        total_distance = sum(path_nodes[i].distance_to(path_nodes[i + 1])
                             for i in range(len(path_nodes) - 1))

        stats = {
            'total_time_hours': total_time,
            'total_fuel_tons': total_fuel,
            'total_distance_km': total_distance,
            'avg_speed_knots': total_distance / (total_time * 1.852) if total_time > 0 else 0,
            'fuel_per_km': total_fuel / total_distance if total_distance > 0 else 0,
            'arrival_time': arrival_times.get(end_node.id),
            'num_nodes': len(path_nodes),
            'search_time_seconds': time.time() - start_search_time,
            'edge_costs': edge_costs  # Добавляем для отладки
        }

        print(f"\n✓ Маршрут найден!")
        print(f"  Узлов: {len(path_nodes)}")
        print(f"  Общее время: {total_time:.2f} ч")
        print(f"  Расход топлива: {total_fuel:.3f} т")
        print(f"  Расстояние: {total_distance:.1f} км")
        print(f"  Средняя скорость: {stats['avg_speed_knots']:.1f} узлов")
        print(f"  Время прибытия: {stats['arrival_time']}")
        print(f"  Время поиска: {stats['search_time_seconds']:.3f} сек")

        return path_nodes, stats