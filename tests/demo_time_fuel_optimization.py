#!/usr/bin/env python3
"""
Демонстрация оптимизации маршрута по времени и расходу топлива
с учетом меняющейся погоды
"""

import sys
import os
import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime, timedelta

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.simpl_graph_builder1 import TimeOptimizedGraph
from core.vessel_models import VESSEL_PRESETS


def main():
    """Главная демонстрационная функция"""
    print("\n" + "=" * 70)
    print("⛽ ДЕМОНСТРАЦИЯ ОПТИМИЗАЦИИ: ВРЕМЯ vs РАСХОД ТОПЛИВА")
    print("=" * 70)

    # Время начала маршрута
    start_time = datetime(2024, 1, 1, 8, 0, 0)  # 1 января 2024, 8:00

    # 1. Создаем граф
    print("\n1. СОЗДАНИЕ ГРАФА С ПРОГНОЗОМ ПОГОДЫ")
    print("-" * 40)

    graph = TimeOptimizedGraph(
        lat_min=25.0, lat_max=35.0,
        lon_min=-55.0, lon_max=-45.0,
        resolution=0.2,  # Умеренное разрешение
        start_time=start_time
    )

    graph.print_statistics()

    # 2. Выбираем судно
    print("\n2. ВЫБОР СУДНА И МАРШРУТА")
    print("-" * 40)

    vessel = VESSEL_PRESETS["govnovoz"]

    print(f"Судно: {vessel.name}")
    print(f"Базовая скорость: {vessel.base_speed_knots} узлов")
    print(f"Диапазон скоростей: {vessel.min_speed_knots}-{vessel.max_speed_knots} узлов")
    print(f"Расход топлива:")
    print(f"  - 8 узлов: {vessel.get_fuel_consumption(8):.3f} т/ч")
    print(f"  - 10 узлов: {vessel.get_fuel_consumption(10):.3f} т/ч")
    print(f"  - 12 узлов: {vessel.get_fuel_consumption(12):.3f} т/ч")

    # 3. Определяем маршрут
    print("\n3. ОПРЕДЕЛЕНИЕ МАРШРУТА")
    print("-" * 40)

    start_point = (27.0, -53.0)
    end_point = (33.0, -47.0)

    print(f"Старт: {start_point}")
    print(f"Финиш: {end_point}")
    print(f"Время отправления: {start_time}")

    # 4. Тестируем разные стратегии оптимизации
    print("\n4. ТЕСТИРОВАНИЕ СТРАТЕГИЙ ОПТИМИЗАЦИИ")
    print("-" * 40)

    strategies = [
        ("Минимизация времени", 10.0, 0.1),  # Время важно, топливо почти не важно
        ("Минимизация топлива", 0.1, 10.0),  # Топливо важно, время почти не важно
        ("Сбалансированная", 1.0, 1.0),  # Равный вес
        ("Экономичная", 1.0, 5.0),  # Топливо в 5 раз важнее времени
    ]

    results = {}

    for name, time_weight, fuel_weight in strategies:
        print(f"\n{'=' * 60}")
        print(f"СТРАТЕГИЯ: {name}")
        print(f"Вес времени: {time_weight}, Вес топлива: {fuel_weight}")
        print(f"{'=' * 60}")

        path, stats = graph.find_optimal_route(
            vessel=vessel,
            start_lat=start_point[0], start_lon=start_point[1],
            end_lat=end_point[0], end_lon=end_point[1],
            time_weight=time_weight,
            fuel_weight=fuel_weight,
            departure_time=start_time
        )

        if path:
            results[name] = {
                'path': path,
                'stats': stats,
                'time_weight': time_weight,
                'fuel_weight': fuel_weight
            }

    # 5. Сравниваем результаты
    print("\n5. СРАВНЕНИЕ РЕЗУЛЬТАТОВ")
    print("-" * 40)

    print(f"\n{'Стратегия':<25} {'Время (ч)':<12} {'Топливо (т)':<12} {'Дистанция (км)':<15} {'Ср. скорость':<12}")
    print("-" * 80)

    for name, data in results.items():
        stats = data['stats']
        print(f"{name:<25} {stats['total_time_hours']:<12.2f} "
              f"{stats['total_fuel_tons']:<12.3f} {stats['total_distance_km']:<15.1f} "
              f"{stats['avg_speed_knots']:<12.1f}")

    # 6. Анализ компромиссов
    print("\n6. АНАЛИЗ КОМПРОМИССОВ")
    print("-" * 40)

    if len(results) >= 2:
        # Сравниваем первую и вторую стратегии
        strategies_list = list(results.keys())
        time_opt = results[strategies_list[0]]['stats']
        fuel_opt = results[strategies_list[1]]['stats']

        time_saving = time_opt['total_time_hours'] - fuel_opt['total_time_hours']
        fuel_saving = fuel_opt['total_fuel_tons'] - time_opt['total_fuel_tons']

        print(f"\nСравнение 'Минимизация времени' vs 'Минимизация топлива':")
        print(f"  Выигрыш во времени: {abs(time_saving):.2f} ч "
              f"({abs(time_saving) / fuel_opt['total_time_hours'] * 100:.1f}%)")
        print(f"  Выигрыш в топливе: {abs(fuel_saving):.3f} т "
              f"({abs(fuel_saving) / time_opt['total_fuel_tons'] * 100:.1f}%)")

        if time_saving < 0:
            print(f"  Стратегия времени быстрее на {-time_saving:.2f} ч, "
                  f"но расходует на {fuel_saving:.3f} т топлива больше")
        else:
            print(f"  Стратегия топлива экономит {fuel_saving:.3f} т топлива, "
                  f"но медленнее на {time_saving:.2f} ч")

    # 7. Визуализация
    print("\n7. ВИЗУАЛИЗАЦИЯ РЕЗУЛЬТАТОВ")
    print("-" * 40)

    visualize_results(results, start_point, end_point, start_time)

    print("\n" + "=" * 70)
    print("✅ ДЕМОНСТРАЦИЯ ЗАВЕРШЕНА")
    print("=" * 70)

    return graph, results


def visualize_results(results, start_point, end_point, start_time):
    """Визуализация результатов оптимизации"""
    print("Создание графиков...")

    fig, axes = plt.subplots(2, 3, figsize=(16, 10))

    colors = ['blue', 'green', 'red', 'purple']

    # 1. Карта с маршрутами
    ax1 = axes[0, 0]

    for idx, (name, data) in enumerate(results.items()):
        path = data['path']
        stats = data['stats']

        lons = [node.lon for node in path]
        lats = [node.lat for node in path]

        label = f"{name}\n{stats['total_time_hours']:.1f}ч, {stats['total_fuel_tons']:.2f}т"
        ax1.plot(lons, lats, '-', color=colors[idx], linewidth=2,
                 alpha=0.7, label=label)

    # Старт и финиш
    ax1.scatter([start_point[1]], [start_point[0]], c='green', s=200,
                edgecolors='black', linewidth=2, label='Старт', zorder=10)
    ax1.scatter([end_point[1]], [end_point[0]], c='red', s=200,
                edgecolors='black', linewidth=2, label='Финиш', zorder=10)

    ax1.set_xlabel('Долгота (°)')
    ax1.set_ylabel('Широта (°)')
    ax1.set_title('Оптимальные маршруты для разных стратегий')
    ax1.legend(fontsize=8, loc='upper right')
    ax1.grid(True, alpha=0.2)

    # 2. Сравнение времени
    ax2 = axes[0, 1]

    names = list(results.keys())
    times = [results[name]['stats']['total_time_hours'] for name in names]

    bars = ax2.bar(names, times, color=colors[:len(names)])
    ax2.set_xlabel('Стратегия')
    ax2.set_ylabel('Время (часы)')
    ax2.set_title('Общее время пути')
    ax2.set_xticklabels(names, rotation=45, ha='right')
    ax2.grid(True, alpha=0.3, axis='y')

    for bar, time_val in zip(bars, times):
        height = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width() / 2., height + 0.1,
                 f'{time_val:.1f} ч', ha='center', va='bottom', fontsize=9)

    # 3. Сравнение расхода топлива
    ax3 = axes[0, 2]

    fuels = [results[name]['stats']['total_fuel_tons'] for name in names]

    bars = ax3.bar(names, fuels, color=colors[:len(names)])
    ax3.set_xlabel('Стратегия')
    ax3.set_ylabel('Расход топлива (тонны)')
    ax3.set_title('Общий расход топлива')
    ax3.set_xticklabels(names, rotation=45, ha='right')
    ax3.grid(True, alpha=0.3, axis='y')

    for bar, fuel_val in zip(bars, fuels):
        height = bar.get_height()
        ax3.text(bar.get_x() + bar.get_width() / 2., height + 0.01,
                 f'{fuel_val:.3f} т', ha='center', va='bottom', fontsize=9)

    # 4. Парето-фронт (время vs топливо)
    ax4 = axes[1, 0]

    for idx, (name, data) in enumerate(results.items()):
        stats = data['stats']
        ax4.scatter(stats['total_time_hours'], stats['total_fuel_tons'],
                    color=colors[idx], s=100, label=name, zorder=5)

        # Аннотация
        ax4.annotate(name,
                     (stats['total_time_hours'], stats['total_fuel_tons']),
                     xytext=(10, 10), textcoords='offset points',
                     fontsize=9, alpha=0.8)

    ax4.set_xlabel('Время (часы)')
    ax4.set_ylabel('Расход топлива (тонны)')
    ax4.set_title('Парето-фронт: компромисс время/топливо')
    ax4.grid(True, alpha=0.2)

    # 5. Эффективность (топливо на км)
    ax5 = axes[1, 1]

    efficiencies = []
    for name in names:
        stats = results[name]['stats']
        if stats['total_distance_km'] > 0:
            efficiency = stats['total_fuel_tons'] / stats['total_distance_km'] * 1000  # т/1000 км
            efficiencies.append(efficiency)
        else:
            efficiencies.append(0)

    bars = ax5.bar(names, efficiencies, color=colors[:len(names)])
    ax5.set_xlabel('Стратегия')
    ax5.set_ylabel('Расход топлива (т/1000 км)')
    ax5.set_title('Эффективность использования топлива')
    ax5.set_xticklabels(names, rotation=45, ha='right')
    ax5.grid(True, alpha=0.3, axis='y')

    for bar, eff in zip(bars, efficiencies):
        height = bar.get_height()
        ax5.text(bar.get_x() + bar.get_width() / 2., height + 0.1,
                 f'{eff:.2f}', ha='center', va='bottom', fontsize=9)

    # 6. Временная шкала прибытия
    ax6 = axes[1, 2]

    arrival_times = []
    for name in names:
        stats = results[name]['stats']
        if stats.get('arrival_time'):
            arrival_times.append(stats['arrival_time'])
        else:
            arrival_times.append(start_time)

    # Преобразуем в часы от начала
    hours_from_start = [(t - start_time).total_seconds() / 3600 for t in arrival_times]

    bars = ax6.bar(names, hours_from_start, color=colors[:len(names)])
    ax6.set_xlabel('Стратегия')
    ax6.set_ylabel('Время в пути (часы)')
    ax6.set_title('Время прибытия от времени отправления')
    ax6.set_xticklabels(names, rotation=45, ha='right')
    ax6.grid(True, alpha=0.3, axis='y')

    for bar, hours in zip(bars, hours_from_start):
        height = bar.get_height()
        # Рассчитываем время прибытия
        arrival = start_time + timedelta(hours=hours)
        ax6.text(bar.get_x() + bar.get_width() / 2., height + 0.1,
                 f'{arrival.strftime("%H:%M")}', ha='center', va='bottom', fontsize=9)

    plt.suptitle(f'Оптимизация маршрута: время vs расход топлива\n'
                 f'Время отправления: {start_time.strftime("%Y-%m-%d %H:%M")}',
                 fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig('time_fuel_optimization.png', dpi=150, bbox_inches='tight')
    print("График сохранен как 'time_fuel_optimization.png'")
    plt.show()


if __name__ == "__main__":
    try:
        graph, results = main()

        # Дополнительная информация
        print("\n📊 ДОПОЛНИТЕЛЬНЫЙ АНАЛИЗ:")
        print("-" * 40)

        # Прогноз погоды
        print("\nПрогноз погоды на первые 24 часа:")
        print(f"{'Время':<20} {'Ветер':<15} {'Волны':<15} {'Течение':<15}")
        print("-" * 65)

        for i, interval in enumerate(graph.weather_forecast.intervals[:6]):  # Первые 6 интервалов
            print(f"{interval.start_time.strftime('%H:%M')}-{interval.end_time.strftime('%H:%M'):<20} "
                  f"{interval.wind_speed_knots:.1f} kt/{interval.wind_direction_deg:.0f}° "
                  f"{interval.wave_height_m:.1f} m/{interval.wave_direction_deg:.0f}° "
                  f"{interval.current_speed_knots:.1f} kt/{interval.current_direction_deg:.0f}°")

    except Exception as e:
        print(f"Ошибка: {e}")
        import traceback

        traceback.print_exc()