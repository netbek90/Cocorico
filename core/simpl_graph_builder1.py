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


@dataclass
class Node:
    """Простой узел графа"""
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