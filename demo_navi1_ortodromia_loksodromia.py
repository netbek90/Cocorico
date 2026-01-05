#!/usr/bin/env python3
"""
Тестирование навигации на графе: проверка, что путь по графу
ближе к ортодромии, чем к локсодромии
"""

import sys
import os
import math
import numpy as np
import matplotlib.pyplot as plt

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.simpl_graph_builder1 import SimpleGridGraph, Node


def test_graph_efficiency():
    """Тестирование эффективности графа"""
    print("\n" + "=" * 70)
    print("ТЕСТИРОВАНИЕ ЭФФЕКТИВНОСТИ ГРАФА")
    print("=" * 70)

    # Создаем граф в области, где можем проверить разницу
    graph = SimpleGridGraph(
        lat_min=40.0, lat_max=50.0,  # Средние широты
        lon_min=-60.0, lon_max=-40.0,
        resolution=0.2
    )

    # Тестовые маршруты на одной широте
    test_cases = [
        {
            'name': 'Короткий маршрут (10° долготы)',
            'start': (45.0, -55.0),
            'end': (45.0, -45.0),
            'expected_advantage': 0.05  # Ожидаемый выигрыш 5%
        },
        {
            'name': 'Средний маршрут (15° долготы)',
            'start': (45.0, -57.5),
            'end': (45.0, -42.5),
            'expected_advantage': 0.10  # Ожидаемый выигрыш 10%
        },
        {
            'name': 'Близко к границе (макс. 20° долготы)',
            'start': (45.0, -59.0),
            'end': (45.0, -41.0),
            'expected_advantage': 0.15  # Ожидаемый выигрыш 15%
        }
    ]

    results = []

    for case in test_cases:
        print(f"\n📏 {case['name']}:")
        print(f"  Старт: {case['start']}")
        print(f"  Финиш: {case['end']}")

        # Рассчитываем теоретические расстояния
        start_node = Node(0, case['start'][0], case['start'][1])
        end_node = Node(1, case['end'][0], case['end'][1])

        ortho_dist = start_node.distance_orthodromic(end_node)
        loxo_dist = start_node.distance_loxodromic(end_node)

        print(f"  📐 Ортодромия: {ortho_dist:.2f} км")
        print(f"  📏 Локсодромия: {loxo_dist:.2f} км")
        print(f"  ⚖️  Теоретический выигрыш: {(loxo_dist / ortho_dist - 1) * 100:.1f}%")

        # Ищем путь по графу
        path = graph.find_shortest_path(
            case['start'][0], case['start'][1],
            case['end'][0], case['end'][1]
        )

        if path:
            # Считаем расстояние по графу
            graph_dist = 0
            for i in range(len(path) - 1):
                graph_dist += path[i].distance_to(path[i + 1])

            print(f"  🗺️  Путь по графу: {graph_dist:.2f} км")
            print(f"  📊 Эффективность графа: {ortho_dist / graph_dist * 100:.1f}%")

            # Проверяем корректность
            if graph_dist < ortho_dist:
                print(f"  ❌ ОШИБКА: Путь по графу ({graph_dist:.2f} км) короче ортодромии ({ortho_dist:.2f} км)!")
            elif graph_dist > loxo_dist:
                print(f"  ⚠️  Путь по графу длиннее локсодромии - алгоритм неэффективен")
            else:
                # Рассчитываем, насколько путь по графу близок к оптимальному
                optimality = (loxo_dist - graph_dist) / (loxo_dist - ortho_dist) * 100
                print(f"  ✓ Путь по графу на {optimality:.1f}% оптимальнее локсодромии")

            results.append({
                'name': case['name'],
                'ortho': ortho_dist,
                'loxo': loxo_dist,
                'graph': graph_dist,
                'path': path,
                'optimality': optimality if 'optimality' in locals() else 0
            })
        else:
            print("  ✗ Путь не найден")
            results.append({
                'name': case['name'],
                'ortho': ortho_dist,
                'loxo': loxo_dist,
                'graph': None,
                'path': None,
                'optimality': 0
            })

    # Визуализация
    visualize_results(graph, results)

    return graph, results


def visualize_results(graph, results):
    """Визуализация результатов тестирования"""
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))

    # 1. Карта с маршрутами
    ax1 = axes[0, 0]

    # Границы области
    ax1.plot([graph.lon_min, graph.lon_max, graph.lon_max, graph.lon_min, graph.lon_min],
             [graph.lat_min, graph.lat_min, graph.lat_max, graph.lat_max, graph.lat_min],
             'k-', linewidth=1, alpha=0.5)

    colors = ['blue', 'green', 'red']

    for idx, result in enumerate(results):
        if result['path']:
            lons = [node.lon for node in result['path']]
            lats = [node.lat for node in result['path']]

            ax1.plot(lons, lats, '-', color=colors[idx], linewidth=2,
                     alpha=0.7, label=result['name'])

            # Старт и финиш
            ax1.plot(lons[0], lats[0], 'go', markersize=8, markeredgecolor='black')
            ax1.plot(lons[-1], lats[-1], 'ro', markersize=8, markeredgecolor='black')

    ax1.set_xlabel('Долгота (°)')
    ax1.set_ylabel('Широта (°)')
    ax1.set_title('Маршруты по графу')
    ax1.legend()
    ax1.grid(True, alpha=0.2)

    # 2. Сравнение расстояний
    ax2 = axes[0, 1]

    names = [r['name'] for r in results if r['graph'] is not None]
    ortho_dists = [r['ortho'] for r in results if r['graph'] is not None]
    loxo_dists = [r['loxo'] for r in results if r['graph'] is not None]
    graph_dists = [r['graph'] for r in results if r['graph'] is not None]

    x = np.arange(len(names))
    width = 0.25

    ax2.bar(x - width, ortho_dists, width, label='Ортодромия', color='lightblue')
    ax2.bar(x, graph_dists, width, label='Граф', color='lightgreen')
    ax2.bar(x + width, loxo_dists, width, label='Локсодромия', color='lightcoral')

    ax2.set_xlabel('Маршрут')
    ax2.set_ylabel('Расстояние (км)')
    ax2.set_title('Сравнение расстояний')
    ax2.set_xticks(x)
    ax2.set_xticklabels([n[:10] + '...' for n in names])
    ax2.legend()

    # 3. Оптимальность пути
    ax3 = axes[1, 0]

    optimalities = [r['optimality'] for r in results if r['graph'] is not None]

    bars = ax3.bar(names, optimalities, color=['blue', 'green', 'red'])

    ax3.axhline(y=100, color='k', linestyle='--', alpha=0.5, label='Идеал (100%)')
    ax3.axhline(y=0, color='r', linestyle=':', alpha=0.5, label='Локсодромия (0%)')

    ax3.set_xlabel('Маршрут')
    ax3.set_ylabel('Оптимальность (%)')
    ax3.set_title('Насколько путь по графу лучше локсодромии\n(100% = ортодромия, 0% = локсодромия)')
    ax3.set_xticklabels([n[:10] + '...' for n in names], rotation=45)
    ax3.legend()

    # Добавляем значения на столбцы
    for bar, opt in zip(bars, optimalities):
        height = bar.get_height()
        ax3.text(bar.get_x() + bar.get_width() / 2., height + 1,
                 f'{opt:.1f}%', ha='center', va='bottom', fontsize=9)

    # 4. Отклонение от ортодромии
    ax4 = axes[1, 1]

    deviations = []
    for r in results:
        if r['graph']:
            deviation = (r['graph'] - r['ortho']) / r['ortho'] * 100
            deviations.append(deviation)

    bars = ax4.bar(names, deviations, color=['blue', 'green', 'red'])

    ax4.axhline(y=0, color='k', linestyle='--', alpha=0.5, label='Идеал (0%)')

    ax4.set_xlabel('Маршрут')
    ax4.set_ylabel('Отклонение от ортодромии (%)')
    ax4.set_title('Насколько путь по графу длиннее ортодромии\n(чем меньше, тем лучше)')
    ax4.set_xticklabels([n[:10] + '...' for n in names], rotation=45)
    ax4.legend()

    # Добавляем значения
    for bar, dev in zip(bars, deviations):
        height = bar.get_height()
        ax4.text(bar.get_x() + bar.get_width() / 2., height + 0.1,
                 f'{dev:.2f}%', ha='center', va='bottom', fontsize=9)

    plt.suptitle('Тестирование эффективности графа: Ортодромия vs Граф vs Локсодромия',
                 fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig('graph_efficiency_test.png', dpi=150, bbox_inches='tight')
    print("\n📊 Графики сохранены в 'graph_efficiency_test.png'")
    plt.show()


def test_graph_connectivity_at_same_latitude():
    """Тест связности графа для точек на одной широте"""
    print("\n" + "=" * 70)
    print("ТЕСТ СВЯЗНОСТИ НА ОДНОЙ ШИРОТЕ")
    print("=" * 70)

    # Создаем граф
    graph = SimpleGridGraph(
        lat_min=40.0, lat_max=50.0,
        lon_min=-60.0, lon_max=-40.0,
        resolution=0.5  # Более грубая сетка для наглядности
    )

    # Проверяем, что граф связен
    is_connected = graph.check_connectivity()

    if not is_connected:
        print("❌ Граф не связен! Тестирование невозможно.")
        return

    # Ищем путь между точками на одной широте
    start_lat = 45.0
    end_lat = 45.0

    # Разные разницы долгот
    delta_lons = [5, 10, 15, 20]

    for delta_lon in delta_lons:
        start_lon = graph.lon_min + 2  # Немного отступаем от границы
        end_lon = start_lon + delta_lon

        # Проверяем, что точки внутри области
        if end_lon > graph.lon_max:
            end_lon = graph.lon_max - 2

        print(f"\nΔλ = {delta_lon}°:")
        print(f"  Старт: ({start_lat}, {start_lon})")
        print(f"  Финиш: ({end_lat}, {end_lon})")

        path = graph.find_shortest_path(start_lat, start_lon, end_lat, end_lon)

        if path:
            # Анализируем путь
            latitudes_in_path = [node.lat for node in path]
            min_lat = min(latitudes_in_path)
            max_lat = max(latitudes_in_path)
            avg_lat = sum(latitudes_in_path) / len(latitudes_in_path)

            print(f"  ✓ Путь найден: {len(path)} узлов")
            print(f"  📈 Широты в пути: min={min_lat:.2f}°, max={max_lat:.2f}°, avg={avg_lat:.2f}°")

            # Идеальный путь должен отклоняться к северу (для северного полушария)
            if avg_lat > start_lat:
                print(f"  ✅ Путь отклоняется к северу: +{avg_lat - start_lat:.2f}°")
            elif avg_lat < start_lat:
                print(f"  ⚠️  Путь отклоняется к югу: {avg_lat - start_lat:.2f}°")
            else:
                print(f"  ⚠️  Путь идет строго по широте")
        else:
            print("  ✗ Путь не найден")

    return graph


def main():
    """Главная функция тестирования"""
    print("\n" + "=" * 70)
    print("🚢 КОМПЛЕКСНОЕ ТЕСТИРОВАНИЕ НАВИГАЦИИ НА ГРАФЕ")
    print("=" * 70)

    # 1. Тестирование эффективности графа
    print("\n1. ТЕСТИРОВАНИЕ ЭФФЕКТИВНОСТИ")
    graph1, results1 = test_graph_efficiency()

    # 2. Тест связности на одной широте
    print("\n2. ТЕСТ СВЯЗНОСТИ НА ОДНОЙ ШИРОТЕ")
    graph2 = test_graph_connectivity_at_same_latitude()

    # 3. Заключение
    print("\n" + "=" * 70)
    print("📋 ЗАКЛЮЧЕНИЕ:")
    print("=" * 70)
    print("Для проверки адекватности перехода между узлами на одной широте:")
    print("1. ✅ Путь по графу должен быть длиннее ортодромии, но короче локсодромии")
    print("2. ✅ Путь должен отклоняться в сторону полюса (для экономии расстояния)")
    print("3. ✅ Эффективность должна расти с увеличением разницы долгот")
    print("4. ❌ Если путь идет строго по одной широте - алгоритм не оптимален")
    print("\n📊 Критерии успеха:")
    print("   - Отклонение от ортодромии: < 5% (для хорошего графа)")
    print("   - Выигрыш относительно локсодромии: > 50% от максимально возможного")
    print("   - Средняя широта пути > исходной широты (для северного полушария)")
    print("=" * 70)

    return graph1, results1, graph2


if __name__ == "__main__":
    try:
        graph1, results1, graph2 = main()
    except Exception as e:
        print(f"Ошибка: {e}")
        import traceback

        traceback.print_exc()