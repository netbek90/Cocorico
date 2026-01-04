"""
Простой поиск пути (обертка над методом графа) - ИСПРАВЛЕННАЯ ВЕРСИЯ
"""

from typing import List, Tuple
from core.simpl_graph_builder1 import SimpleGridGraph, Node


class PathFinder:
    """Простой поиск пути"""

    @staticmethod
    def find_path(graph: SimpleGridGraph,
                  start_coords: Tuple[float, float],
                  end_coords: Tuple[float, float]) -> List[Node]:
        """
        Находит путь между двумя точками

        Args:
            graph: граф
            start_coords: (широта, долгота) старта
            end_coords: (широта, долгота) финиша

        Returns:
            Список узлов пути
        """
        return graph.find_shortest_path(
            start_coords[0], start_coords[1],
            end_coords[0], end_coords[1]
        )

    @staticmethod
    def test_path_finding(graph: SimpleGridGraph):
        """Тестирует поиск пути на разных маршрутах"""
        print("\n" + "="*60)
        print("ТЕСТИРОВАНИЕ ПОИСКА ПУТИ")
        print("="*60)

        test_results = []

        # Тест 1: Короткий путь по диагонали
        print("\n[Тест 1] Короткий диагональный путь")
        test_start = (27.0, -52.0)
        test_end = (28.0, -51.0)

        print(f"Старт: {test_start}")
        print(f"Финиш: {test_end}")

        path1 = PathFinder.find_path(graph, test_start, test_end)

        if path1:
            straight_dist = graph.get_node_at(*test_start).distance_to(graph.get_node_at(*test_end))
            path_dist = sum(path1[i].distance_to(path1[i+1]) for i in range(len(path1)-1))

            print(f"  ✓ Найден путь из {len(path1)} узлов")
            print(f"  Прямое расстояние: {straight_dist:.2f} км")
            print(f"  Расстояние по графу: {path_dist:.2f} км")
            print(f"  Отношение: {path_dist/straight_dist:.3f} (должно быть ≥ 1.0)")

            if path_dist < straight_dist:
                print("  ⚠️  ВНИМАНИЕ: Расстояние по графу меньше прямой линии! (невозможно)")
            elif abs(path_dist - straight_dist) < 0.1:
                print("  ✓ Идеально: путь почти прямой")
            else:
                print(f"  ✓ Нормально: путь длиннее на {(path_dist/straight_dist - 1)*100:.1f}%")
        else:
            print("  ✗ Путь не найден")

        test_results.append(path1)

        # Тест 2: Длинный путь через всю область
        print("\n[Тест 2] Длинный путь через область")
        test_start2 = (graph.lat_min + 1.0, graph.lon_min + 1.0)
        test_end2 = (graph.lat_max_corrected - 1.0, graph.lon_max_corrected - 1.0)

        print(f"Старт: {test_start2}")
        print(f"Финиш: {test_end2}")

        path2 = PathFinder.find_path(graph, test_start2, test_end2)

        if path2:
            straight_dist = graph.get_node_at(*test_start2).distance_to(graph.get_node_at(*test_end2))
            path_dist = sum(path2[i].distance_to(path2[i+1]) for i in range(len(path2)-1))

            print(f"  ✓ Найден путь из {len(path2)} узлов")
            print(f"  Прямое расстояние: {straight_dist:.2f} км")
            print(f"  Расстояние по графу: {path_dist:.2f} км")
            print(f"  Отношение: {path_dist/straight_dist:.3f} (должно быть ≥ 1.0)")

            if path_dist < straight_dist:
                print("  ❌ ОШИБКА: Расстояние по графу меньше прямой линии!")
            else:
                print(f"  ✓ Корректно: путь длиннее прямой линии")
        else:
            print("  ✗ Путь не найден")

        test_results.append(path2)

        # Тест 3: Очень короткий путь (соседние узлы)
        print("\n[Тест 3] Путь между соседними узлами сетки")

        # Находим два действительно соседних узла
        node1 = graph.get_node_by_index(0, 0)  # Левый нижний угол
        if node1:
            # Пытаемся найти соседа справа
            node2 = graph.get_node_by_index(0, 1)  # Тот же ряд, следующий столбец

            if node1 and node2:
                print(f"Узел 1: {node1}")
                print(f"Узел 2: {node2}")

                path3 = graph.find_shortest_path(node1.lat, node1.lon, node2.lat, node2.lon)

                if path3:
                    print(f"  ✓ Найден путь из {len(path3)} узлов")
                    print(f"  Ожидалось: 2 узла (соседи)")

                    if len(path3) == 2:
                        print("  ✓ Идеально: путь состоит из 2 узлов")
                    else:
                        print(f"  ⚠️  Неожиданно: путь из {len(path3)} узлов вместо 2")

                    # Проверяем расстояние
                    direct_dist = node1.distance_to(node2)
                    path_dist = sum(path3[i].distance_to(path3[i+1]) for i in range(len(path3)-1))

                    print(f"  Прямое расстояние: {direct_dist:.2f} км")
                    print(f"  Расстояние по графу: {path_dist:.2f} км")

                    if abs(direct_dist - path_dist) < 0.01:
                        print("  ✓ Расстояния совпадают")
                    else:
                        print(f"  ⚠️  Расстояния различаются: разница {abs(direct_dist - path_dist):.4f} км")
                else:
                    print("  ✗ Путь не найден между соседними узлами!")
            else:
                print("  ✗ Не удалось найти соседние узлы для теста")
        else:
            print("  ✗ Не удалось найти узлы для теста")

        test_results.append(path3 if 'path3' in locals() else None)

        print("\n" + "="*60)

        return test_results