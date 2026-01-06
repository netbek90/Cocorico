#!/usr/bin/env python3
"""
Демонстрация динамической маршрутизации с учетом судов и погодных условий
"""

import sys
import os
import matplotlib.pyplot as plt
import numpy as np
from typing import Dict, Tuple, List

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.simpl_graph_builder1 import DynamicOceanGraph
from core.vessel_models import Vessel, VESSEL_PRESETS
from core.physics_engine import WeatherConditions


def main():
    """Главная демонстрационная функция"""
    print("\n" + "=" * 70)
    print("🚢 ДЕМОНСТРАЦИЯ ДИНАМИЧЕСКОЙ МАРШРУТИЗАЦИИ")
    print("=" * 70)

    # 1. Создаем граф
    print("\n1. СОЗДАНИЕ ГРАФА С ПОГОДНЫМИ УСЛОВИЯМИ")
    print("-" * 40)

    graph = DynamicOceanGraph(
        lat_min=25.0, lat_max=35.0,
        lon_min=-55.0, lon_max=-45.0,
        resolution=0.5  # Увеличиваем шаг для быстродействия
    )

    graph.print_statistics()

    # 2. Выбираем суда для сравнения
    print("\n2. ВЫБОР СУДОВ ДЛЯ СРАВНЕНИЯ")
    print("-" * 40)

    vessels = [
        VESSEL_PRESETS["fast_container"],
        VESSEL_PRESETS["govnovoz"],
        VESSEL_PRESETS["tanker"],
        VESSEL_PRESETS["fishing_boat"],
        VESSEL_PRESETS["sailing_yacht"]
    ]

    for i, vessel in enumerate(vessels, 1):
        print(f"{i}. {vessel.name}")
        print(f"   Тип: {vessel.vessel_type.value}")
        print(f"   Скорость: {vessel.cruising_speed_knots}/{vessel.max_speed_knots} узлов")
        print(f"   Длина: {vessel.length_m} м")
        print()

    # 3. Определяем маршрут
    print("\n3. ОПРЕДЕЛЕНИЕ МАРШРУТА")
    print("-" * 40)

    start_point = (27.0, -53.0)
    end_point = (33.0, -47.0)

    print(f"Старт: {start_point}")
    print(f"Финиш: {end_point}")

    # Прямое расстояние для справки
    from core.physics_engine import PhysicsEngine
    physics = PhysicsEngine()
    distance = physics.calculate_route_time(
        graph.nodes[0].distance_to(graph.nodes[-1]),
        vessels[0].cruising_speed_knots
    )
    print(f"Прямое расстояние: {distance:.1f} км")

    # 4. Сравниваем маршруты для разных судов
    print("\n4. СРАВНЕНИЕ МАРШРУТОВ ДЛЯ РАЗНЫХ СУДОВ")
    print("-" * 40)

    results = graph.compare_vessels(vessels, *start_point, *end_point)

    # 5. Анализ результатов
    print("\n5. АНАЛИЗ РЕЗУЛЬТАТОВ")
    print("-" * 40)

    vessel_names = []
    travel_times = []
    path_lengths = []

    for vessel_name, (path, time_hours) in results.items():
        if path:
            distance = sum(path[i].distance_to(path[i + 1]) for i in range(len(path) - 1))
            vessel_names.append(vessel_name)
            travel_times.append(time_hours)
            path_lengths.append(distance)

    if vessel_names:
        # Находим лучшее судно по времени
        best_idx = np.argmin(travel_times)
        worst_idx = np.argmax(travel_times)

        print(f"\n🏆 Лучшее судно по времени: {vessel_names[best_idx]}")
        print(f"   Время: {travel_times[best_idx]:.1f} ч")
        print(f"   Расстояние: {path_lengths[best_idx]:.1f} км")

        print(f"\n🐌 Худшее судно по времени: {vessel_names[worst_idx]}")
        print(f"   Время: {travel_times[worst_idx]:.1f} ч")
        print(f"   Расстояние: {path_lengths[worst_idx]:.1f} км")

        # Разница во времени
        if travel_times[worst_idx] > 0:
            time_ratio = travel_times[worst_idx] / travel_times[best_idx]
            print(f"\n📊 Разница во времени: в {time_ratio:.1f} раз")
            print(f"   (самое быстрое судно быстрее самого медленного)")

    # 6. Визуализация
    print("\n6. ВИЗУАЛИЗАЦИЯ РЕЗУЛЬТАТОВ")
    print("-" * 40)

    visualize_results(graph, results, start_point, end_point)

    print("\n" + "=" * 70)
    print("✅ ДЕМОНСТРАЦИЯ ЗАВЕРШЕНА")
    print("=" * 70)

    return graph, results


def visualize_results(graph: DynamicOceanGraph,
                      results: Dict[str, Tuple[List, float]],
                      start_point: Tuple[float, float],
                      end_point: Tuple[float, float]):
    """Визуализация результатов сравнения"""
    print("Создание графиков...")

    fig, axes = plt.subplots(2, 2, figsize=(14, 10))

    colors = ['blue', 'green', 'red', 'purple']

    # 1. Карта с маршрутами
    ax1 = axes[0, 0]

    # Границы области
    ax1.plot([graph.lon_min, graph.lon_max, graph.lon_max, graph.lon_min, graph.lon_min],
             [graph.lat_min, graph.lat_min, graph.lat_max, graph.lat_max, graph.lat_min],
             'k-', linewidth=1, alpha=0.5)

    # Рисуем маршруты для каждого судна
    for idx, (vessel_name, (path, time_hours)) in enumerate(results.items()):
        if path:
            lons = [node.lon for node in path]
            lats = [node.lat for node in path]

            label = f"{vessel_name} ({time_hours:.1f} ч)"
            ax1.plot(lons, lats, '-', color=colors[idx % len(colors)],
                     linewidth=2, alpha=0.7, label=label)

    # Старт и финиш
    ax1.scatter([start_point[1]], [start_point[0]], c='green', s=150,
                edgecolors='black', linewidth=2, label='Старт')
    ax1.scatter([end_point[1]], [end_point[0]], c='red', s=150,
                edgecolors='black', linewidth=2, label='Финиш')

    ax1.set_xlabel('Долгота (°)')
    ax1.set_ylabel('Широта (°)')
    ax1.set_title('Маршруты для разных судов')
    ax1.legend(fontsize=9)
    ax1.grid(True, alpha=0.2)

    # 2. Сравнение времени
    ax2 = axes[0, 1]

    vessel_names = []
    travel_times = []

    for vessel_name, (path, time_hours) in results.items():
        if path:
            vessel_names.append(vessel_name[:15] + '...' if len(vessel_name) > 15 else vessel_name)
            travel_times.append(time_hours)

    if vessel_names:
        bars = ax2.bar(vessel_names, travel_times, color=colors[:len(vessel_names)])
        ax2.set_xlabel('Судно')
        ax2.set_ylabel('Время (часы)')
        ax2.set_title('Время прохождения маршрута')
        ax2.grid(True, alpha=0.3, axis='y')

        # Добавляем значения на столбцы
        for bar, time_val in zip(bars, travel_times):
            height = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width() / 2., height + 0.1,
                     f'{time_val:.1f} ч', ha='center', va='bottom', fontsize=9)

    # 3. Карта погодных условий (ветер)
    ax3 = axes[1, 0]

    # Прореживаем узлы для визуализации
    step = max(1, graph.lat_size // 10)

    wind_speeds = []
    wind_directions = []
    lons_grid = []
    lats_grid = []

    for i in range(0, graph.lat_size, step):
        for j in range(0, graph.lon_size, step):
            node_id = graph.node_grid[i, j]
            if node_id != -1:
                weather = graph.nodes[node_id].weather
                if weather:
                    wind_speeds.append(weather.wind_speed_knots)
                    wind_directions.append(weather.wind_direction_deg)
                    lons_grid.append(graph.lon_min + j * graph.resolution)
                    lats_grid.append(graph.lat_min + i * graph.resolution)

    if wind_speeds:
        # Векторное поле ветра
        u = [ws * np.sin(np.radians(wd)) for ws, wd in zip(wind_speeds, wind_directions)]
        v = [ws * np.cos(np.radians(wd)) for ws, wd in zip(wind_speeds, wind_directions)]

        # Цветовая карта скорости ветра
        scatter = ax3.scatter(lons_grid, lats_grid, c=wind_speeds,
                              cmap='coolwarm', alpha=0.7, s=50)

        # Векторы направления
        ax3.quiver(lons_grid, lats_grid, u, v, color='black', alpha=0.6, scale=100)

        ax3.set_xlabel('Долгота (°)')
        ax3.set_ylabel('Широта (°)')
        ax3.set_title('Карта ветров (скорость и направление)')
        plt.colorbar(scatter, ax=ax3, label='Скорость ветра (узлы)')
        ax3.grid(True, alpha=0.2)

    # 4. Влияние факторов на скорость
    ax4 = axes[1, 1]

    if graph.edge_weights:
        # Берем случайные ребра для анализа
        sample_edges = list(graph.edge_weights.values())[:100]

        wind_effects = [edge.wind_effect for edge in sample_edges]
        wave_effects = [edge.wave_effect for edge in sample_edges]
        speeds = [edge.effective_speed_knots for edge in sample_edges]

        ax4.scatter(wind_effects, speeds, alpha=0.5, label='Влияние ветра')
        ax4.scatter(wave_effects, speeds, alpha=0.5, label='Влияние волн')

        ax4.axvline(x=0, color='k', linestyle='--', alpha=0.3)
        ax4.set_xlabel('Влияние фактора (-1 до 1)')
        ax4.set_ylabel('Эффективная скорость (узлы)')
        ax4.set_title('Влияние ветра и волн на скорость')
        ax4.legend()
        ax4.grid(True, alpha=0.2)

    plt.suptitle('Демонстрация динамической маршрутизации с учетом погодных условий',
                 fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig('dynamic_routing_demo.png', dpi=150, bbox_inches='tight')
    print("График сохранен как 'dynamic_routing_demo.png'")
    plt.show()


if __name__ == "__main__":
    try:
        graph, results = main()

        # Дополнительный анализ
        print("\n📊 ДОПОЛНИТЕЛЬНЫЙ АНАЛИЗ:")
        print("-" * 40)

        # Погодные условия в начале и конце
        start_node = graph.get_node_at(27.0, -53.0)
        end_node = graph.get_node_at(33.0, -47.0)

        if start_node and end_node and start_node.weather and end_node.weather:
            print(f"\nПогодные условия в стартовой точке:")
            print(f"  Ветер: {start_node.weather.wind_speed_knots:.1f} узлов, "
                  f"направление: {start_node.weather.wind_direction_deg:.0f}°")
            print(f"  Волны: {start_node.weather.wave_height_m:.1f} м")
            print(f"  Течение: {start_node.weather.current_speed_knots:.1f} узлов")

            print(f"\nПогодные условия в конечной точке:")
            print(f"  Ветер: {end_node.weather.wind_speed_knots:.1f} узлов, "
                  f"направление: {end_node.weather.wind_direction_deg:.0f}°")
            print(f"  Волны: {end_node.weather.wave_height_m:.1f} м")
            print(f"  Течение: {end_node.weather.current_speed_knots:.1f} узлов")

    except Exception as e:
        print(f"Ошибка: {e}")
        import traceback

        traceback.print_exc()