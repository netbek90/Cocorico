#!/usr/bin/env python3
"""
Простая демонстрация построения графа и поиска пути - ИСПРАВЛЕННАЯ ВЕРСИЯ
"""

import sys
import os
import matplotlib

# Используем неинтерактивный бэкенд для сохранения файлов
matplotlib.use('Agg')

# Добавляем путь к проекту
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.simpl_graph_builder1 import SimpleGridGraph
from visual.visual1 import plot_graph
from algorithms.algo1 import PathFinder


def main():
    """Главная демонстрационная функция"""
    print("\n" + "=" * 60)
    print("🚢 ДЕМОНСТРАЦИЯ ПОСТРОЕНИЯ ГРАФА В ОКЕАНЕ")
    print("=" * 60)

    # Варианты настроек (можно менять)
    DEMO_CHOICE = 2  # 1, 2 или 3

    if DEMO_CHOICE == 1:
        # Демо 1: Маленькая область, высокое разрешение
        print("\nДЕМО 1: Маленькая область, высокое разрешение")
        lat_min, lat_max = 29.0, 32.0  # 2 градуса по широте
        lon_min, lon_max = -50.0, -48.0  # 2 градуса по долготе
        resolution = 0.05  # ~5.5 км
        start_point = (30.5, -49.5)
        end_point = (31.5, -48.5)

    elif DEMO_CHOICE == 2:
        # Демо 2: Средняя область, среднее разрешение (рекомендуется)
        print("\nДЕМО 2: Средняя область, среднее разрешение")
        lat_min, lat_max = 26.0, 35.0  # 10 градусов по широте
        lon_min, lon_max = -55.0, -45.0  # 10 градусов по долготе
        resolution = 0.2  # ~22 км
        start_point = (27.0, -53.0)
        end_point = (33.0, -47.0)

    else:
        # Демо 3: Большая область, низкое разрешение
        print("\nДЕМО 3: Большая область, низкое разрешение")
        lat_min, lat_max = 22.0, 40.0  # 20 градусов по широте
        lon_min, lon_max = -60.0, -40.0  # 20 градусов по долготе
        resolution = 0.5  # ~55 км
        start_point = (25.0, -55.0)
        end_point = (35.0, -45.0)

    try:
        # 1. Создаем граф
        print("\n1. СОЗДАНИЕ ГРАФА")
        print("-" * 40)

        graph = SimpleGridGraph(
            lat_min=lat_min,
            lat_max=lat_max,
            lon_min=lon_min,
            lon_max=lon_max,
            resolution=resolution
        )

        # Выводим статистику
        graph.print_statistics()

        # 2. Проверяем связность
        print("\n2. ПРОВЕРКА СВЯЗНОСТИ")
        print("-" * 40)

        is_connected = graph.check_connectivity()

        if not is_connected:
            print("\n⚠️  ВНИМАНИЕ: Граф не связный! Возможны проблемы с поиском пути.")

        # 3. Тестируем поиск пути
        print("\n3. ТЕСТИРОВАНИЕ ПОИСКА ПУТИ")
        print("-" * 40)

        test_paths = PathFinder.test_path_finding(graph)

        # 4. Основной маршрут
        print("\n4. ОСНОВНОЙ МАРШРУТ")
        print("-" * 40)

        print(f"Старт: {start_point}")
        print(f"Финиш: {end_point}")

        path = graph.find_shortest_path(
            start_point[0], start_point[1],
            end_point[0], end_point[1]
        )

        if path:
            # Рассчитываем статистику
            start_node = graph.get_node_at(start_point[0], start_point[1])
            end_node = graph.get_node_at(end_point[0], end_point[1])

            if start_node and end_node:
                straight_dist = start_node.distance_to(end_node)
                path_dist = 0
                for i in range(len(path) - 1):
                    path_dist += path[i].distance_to(path[i + 1])

                print(f"\n📊 РЕЗУЛЬТАТЫ:")
                print(f"  Прямое расстояние: {straight_dist:.2f} км")
                print(f"  Расстояние по графу: {path_dist:.2f} км")
                print(f"  Узлов в пути: {len(path)}")
                print(
                    f"  Среднее расстояние между узлами: {path_dist / (len(path) - 1):.2f} км" if len(path) > 1 else "")

                if straight_dist > 0:
                    efficiency_ratio = path_dist / straight_dist
                    print(f"  Отношение путей: {efficiency_ratio:.3f}")

                    if efficiency_ratio < 1.0:
                        print("  ❌ КРИТИЧЕСКАЯ ОШИБКА: Путь по графу короче прямой линии!")
                    elif efficiency_ratio < 1.01:
                        print("  ✓ Отлично: путь почти оптимальный")
                    elif efficiency_ratio < 1.1:
                        print("  ✓ Хорошо: небольшое отклонение от оптимального")
                    else:
                        print(f"  ⚠️  Путь значительно длиннее прямой линии: +{(efficiency_ratio - 1) * 100:.1f}%")

        # 5. Визуализация
        print("\n5. ВИЗУАЛИЗАЦИЯ")
        print("-" * 40)

        try:
            # Простая визуализация
            output_file = "graph_simple.png"
            plot_graph(graph, path, filename=output_file)

            # Проверяем, что файл создан
            if os.path.exists(output_file):
                file_size = os.path.getsize(output_file)
                print(f"✓ Файл сохранен: {output_file} ({file_size:,} байт)")
            else:
                print(f"✗ Файл не сохранен: {output_file}")

        except Exception as e:
            print(f"Ошибка при визуализации: {e}")
            import traceback
            traceback.print_exc()

        print("\n" + "=" * 60)
        print("ДЕМОНСТРАЦИЯ ЗАВЕРШЕНА")
        print("=" * 60)

        # Дополнительная информация
        print(f"\n📋 ДОПОЛНИТЕЛЬНАЯ ИНФОРМАЦИЯ:")
        print(f"  Всего узлов в графе: {len(graph.nodes):,}")
        print(f"  Размер сетки: {graph.lat_size}×{graph.lon_size}")
        print(f"  Реальное расстояние между узлами: ~{graph.resolution * 111:.1f} км")
        print(f"  Фактическая область: {graph.lat_min:.2f}°-{graph.lat_max_corrected:.2f}° с.ш., "
              f"{graph.lon_min:.2f}°-{graph.lon_max_corrected:.2f}° в.д.")

        return graph, path

    except Exception as e:
        print(f"\n❌ ОШИБКА: {e}")
        import traceback
        traceback.print_exc()
        return None, None


if __name__ == "__main__":
    graph, path = main()