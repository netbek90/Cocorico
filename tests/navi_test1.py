"""
Тесты навигационных расчетов: ортодромия vs локсодромия
"""

import unittest
import sys
import os
import math

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.simpl_graph_builder1 import SimpleGridGraph, Node


class TestNavigationCalculations(unittest.TestCase):
    """Тесты для проверки корректности навигационных расчетов"""

    def setUp(self):
        """Подготовка тестовых данных"""
        self.R = 6371.0  # Радиус Земли в км

    def test_same_latitude_distance(self):
        """Тест: расстояние между точками на одной широте"""
        # Две точки на экваторе, разнесенные на 1 градус
        point1 = Node(0, 0.0, 0.0)
        point2 = Node(1, 0.0, 1.0)

        # На экваторе 1 градус долготы = ~111 км
        expected_distance_equator = 111.19  # 1° на экваторе

        ortho = point1.distance_orthodromic(point2)
        loxo = point1.calculate_loxodromic_distance(point2)

        print(f"\nТест: точки на экваторе, 1° разницы по долготе")
        print(f"  Ортодромия: {ortho:.2f} км")
        print(f"  Локсодромия: {loxo:.2f} км")
        print(f"  Ожидалось: ~{expected_distance_equator:.2f} км")

        # На экваторе они должны совпадать
        self.assertAlmostEqual(ortho, expected_distance_equator, delta=1.0)
        self.assertAlmostEqual(loxo, expected_distance_equator, delta=1.0)

        # Тест на средней широте
        point3 = Node(2, 45.0, 0.0)
        point4 = Node(3, 45.0, 1.0)

        # На 45° широты 1° долготы = 111 * cos(45°) ≈ 78.5 км
        expected_distance_45deg = 111.19 * math.cos(math.radians(45))

        ortho2 = point3.distance_orthodromic(point4)
        loxo2 = point3.calculate_loxodromic_distance(point4)

        print(f"\nТест: точки на 45° широты, 1° разницы по долготе")
        print(f"  Ортодромия: {ortho2:.2f} км")
        print(f"  Локсодромия: {loxo2:.2f} км")
        print(f"  Ожидалось (локсодромия): ~{expected_distance_45deg:.2f} км")

        # Локсодромия должна быть длиннее ортодромии
        self.assertGreater(loxo2, ortho2)

    def test_orthodromic_vs_loxodromic(self):
        """Тест: сравнение ортодромии и локсодромии для разных маршрутов"""
        test_cases = [
            {
                'name': 'Короткий маршрут на одной широте',
                'point1': (30.0, -50.0),
                'point2': (30.0, -49.0),
                'expected_ratio': 1.0  # На одной широте локсодромия длиннее
            },
            {
                'name': 'Диагональный маршрут',
                'point1': (25.0, -55.0),
                'point2': (35.0, -45.0),
                'expected_ratio': 1.0  # Локсодромия всегда длиннее или равна
            },
            {
                'name': 'Движение по меридиану',
                'point1': (25.0, -50.0),
                'point2': (35.0, -50.0),
                'expected_ratio': 1.0  # На меридиане совпадают
            }
        ]

        for case in test_cases:
            print(f"\n{case['name']}:")
            print(f"  Точка 1: {case['point1']}")
            print(f"  Точка 2: {case['point2']}")

            node1 = Node(0, case['point1'][0], case['point1'][1])
            node2 = Node(1, case['point2'][0], case['point2'][1])

            ortho = node1.distance_orthodromic(node2)
            loxo = node1.calculate_loxodromic_distance(node2)

            print(f"  Ортодромия: {ortho:.2f} км")
            print(f"  Локсодромия: {loxo:.2f} км")

            if ortho > 0:
                ratio = loxo / ortho
                print(f"  Соотношение (локсодромия/ортодромия): {ratio:.3f}")

                # Локсодромия не может быть короче ортодромии!
                self.assertGreaterEqual(ratio, 1.0,
                                        f"Локсодромия ({loxo:.2f} км) короче ортодромии ({ortho:.2f} км) - невозможно!")

                # Для больших расстояний локсодромия значительно длиннее
                if ortho > 1000:
                    self.assertGreater(ratio, 1.01,
                                       f"Для расстояния {ortho:.0f} км локсодромия должна быть заметно длиннее")

    def test_graph_path_vs_orthodromic(self):
        """Тест: путь по графу не может быть короче ортодромии"""
        # Создаем граф
        graph = SimpleGridGraph(
            lat_min=25.0, lat_max=35.0,
            lon_min=-55.0, lon_max=-45.0,
            resolution=0.2
        )

        test_points = [
            ((27.0, -53.0), (33.0, -47.0), "Диагональ через область"),
            ((30.0, -54.0), (30.0, -46.0), "По одной широте"),
            ((26.0, -50.0), (34.0, -50.0), "По одному меридиану"),
        ]

        for (start, end, description) in test_points:
            print(f"\nТест: {description}")
            print(f"  Старт: {start}")
            print(f"  Финиш: {end}")

            # Ортодромическое расстояние
            start_node = Node(0, start[0], start[1])
            end_node = Node(1, end[0], end[1])
            ortho_dist = start_node.distance_orthodromic(end_node)

            # Путь по графу
            path = graph.find_shortest_path(start[0], start[1], end[0], end[1])

            if path:
                # Суммарное расстояние по графу
                graph_dist = 0
                for i in range(len(path) - 1):
                    graph_dist += path[i].distance_orthodromic(path[i + 1])

                print(f"  Ортодромия: {ortho_dist:.2f} км")
                print(f"  Путь по графу: {graph_dist:.2f} км")
                print(f"  Разница: {graph_dist - ortho_dist:+.2f} км")
                print(f"  Отношение: {graph_dist / ortho_dist:.3f}")

                # Критически важная проверка!
                self.assertGreaterEqual(graph_dist, ortho_dist,
                                        f"Путь по графу ({graph_dist:.2f} км) короче ортодромии ({ortho_dist:.2f} км)!")

                # Дополнительно: путь по графу должен быть близок к оптимальному
                # (не более чем на 10% длиннее для такой сетки)
                max_allowed_ratio = 1.1
                self.assertLessEqual(graph_dist / ortho_dist, max_allowed_ratio,
                                     f"Путь по графу слишком длинный: {graph_dist / ortho_dist:.2f} > {max_allowed_ratio}")
            else:
                print("  Путь не найден!")

    def test_bearing_calculation(self):
        """Тест расчета начального курса"""
        # Из Нью-Йорка в Лондон
        ny = Node(0, 40.7, -74.0)
        london = Node(1, 51.5, -0.1)

        bearing = ny.calculate_initial_bearing(london)

        print(f"\nКурс из Нью-Йорка в Лондон:")
        print(f"  Начальный курс: {bearing:.1f}°")
        print(f"  (ожидается ~52-55° северо-восточного направления)")

        # Курс должен быть в пределах 0-360
        self.assertGreaterEqual(bearing, 0)
        self.assertLessEqual(bearing, 360)

        # Для движения на восток по экватору курс должен быть ~90°
        point1 = Node(2, 0.0, 0.0)
        point2 = Node(3, 0.0, 10.0)
        bearing2 = point1.calculate_initial_bearing(point2)

        print(f"\nКурс по экватору на восток:")
        print(f"  Курс: {bearing2:.1f}° (должен быть ~90°)")
        self.assertAlmostEqual(bearing2, 90.0, delta=0.1)


def run_navigation_tests():
    """Запуск навигационных тестов"""
    print("\n" + "=" * 70)
    print("🧭 ТЕСТЫ НАВИГАЦИОННЫХ РАСЧЕТОВ")
    print("=" * 70)

    # Создаем тестовый набор
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestNavigationCalculations)

    # Запускаем тесты
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    print("\n" + "=" * 70)
    print("РЕЗУЛЬТАТЫ ТЕСТОВ:")
    print(f"  Успешно: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"  Провалено: {len(result.failures)}")
    print(f"  Ошибок: {len(result.errors)}")
    print("=" * 70)

    return result


if __name__ == "__main__":
    run_navigation_tests()