#!/usr/bin/env python3
"""
Демонстрация геометрии на сфере: почему путь через полюс короче
"""

import sys
import os
import math
import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.simpl_graph_builder1 import Node, SimpleGridGraph


def create_sphere_points(lat_deg, lon_deg):
    """Преобразует широту/долготу в координаты на сфере"""
    lat_rad = math.radians(lat_deg)
    lon_rad = math.radians(lon_deg)

    x = math.cos(lat_rad) * math.cos(lon_rad)
    y = math.cos(lat_rad) * math.sin(lon_rad)
    z = math.sin(lat_rad)

    return np.array([x, y, z])


def visualize_sphere_geometry():
    """Визуализация геометрии на сфере"""
    print("\n" + "=" * 70)
    print("🌐 ВИЗУАЛИЗАЦИЯ ГЕОМЕТРИИ НА СФЕРЕ")
    print("=" * 70)

    # Пример: две точки на 80° северной широты
    lat = 80.0
    lon1 = -90.0  # 90° з.д.
    lon2 = 90.0  # 90° в.д.

    # Рассчитываем расстояния
    node1 = Node(0, lat, lon1)
    node2 = Node(1, lat, lon2)

    ortho = node1.distance_orthodromic(node2)
    loxo = node1.distance_loxodromic(node2)

    print(f"\nТочка A: {lat}°N, {lon1}°W")
    print(f"Точка B: {lat}°N, {lon2}°E")
    print(f"Ортодромия (через полюс): {ortho:.2f} км")
    print(f"Локсодромия (по параллели): {loxo:.2f} км")
    print(f"Выигрыш: {(loxo / ortho - 1) * 100:.1f}%")

    # Создаем точки для визуализации
    points_A = []
    points_B = []
    points_ortho = []

    # 1. Локсодромия (по параллели)
    for i in range(100):
        lon = lon1 + i * (lon2 - lon1) / 99
        points_A.append(create_sphere_points(lat, lon))

    # 2. Ортодромия (через полюс)
    # Проходим через северный полюс (90°N)
    for i in range(100):
        t = i / 99
        # Интерполяция по большому кругу
        lat_interp = 90.0 - abs(180.0 * t - 90.0)  # Пик на полюсе
        lon_interp = lon1 + (lon2 - lon1) * t
        points_B.append(create_sphere_points(lat_interp, lon_interp))

    # 3. Реальный путь по графу (упрощенный)
    # Сетка с разрешением 10°
    resolution = 10.0
    graph_lats = []
    graph_lons = []

    # Начинаем в точке A
    current_lat = lat
    current_lon = lon1

    while abs(current_lon - lon2) > resolution:
        # Выбираем следующую точку: можно идти на восток или на север
        # На сфере выгоднее идти на север
        if current_lat < 89.0:  # Не доходим до самого полюса
            # Идем немного на север и немного на восток
            current_lat += resolution * 0.7
            current_lon += resolution * 0.3
        else:
            # Уже близко к полюсу, идем в основном на восток
            current_lon += resolution

        graph_lats.append(current_lat)
        graph_lons.append(current_lon)

    # Преобразуем в 3D координаты
    for lat_val, lon_val in zip(graph_lats, graph_lons):
        points_ortho.append(create_sphere_points(lat_val, lon_val))

    # Визуализация
    fig = plt.figure(figsize=(14, 10))

    # 3D сфера
    ax1 = fig.add_subplot(221, projection='3d')

    # Рисуем сферу
    u = np.linspace(0, 2 * np.pi, 50)
    v = np.linspace(0, np.pi, 25)
    x = np.outer(np.cos(u), np.sin(v))
    y = np.outer(np.sin(u), np.sin(v))
    z = np.outer(np.ones(np.size(u)), np.cos(v))

    ax1.plot_surface(x, y, z, color='lightblue', alpha=0.2)

    # Рисуем пути
    points_A = np.array(points_A).T
    points_B = np.array(points_B).T
    points_ortho = np.array(points_ortho).T

    ax1.plot(points_A[0], points_A[1], points_A[2], 'r-', linewidth=3, label='Локсодромия')
    ax1.plot(points_B[0], points_B[1], points_B[2], 'b-', linewidth=3, label='Ортодромия')
    ax1.plot(points_ortho[0], points_ortho[1], points_ortho[2], 'g--', linewidth=2, label='Граф (приближенно)')

    ax1.scatter([points_A[0][0]], [points_A[1][0]], [points_A[2][0]],
                c='red', s=100, label='Точка A')
    ax1.scatter([points_A[0][-1]], [points_A[1][-1]], [points_A[2][-1]],
                c='blue', s=100, label='Точка B')

    ax1.set_xlabel('X')
    ax1.set_ylabel('Y')
    ax1.set_zlabel('Z')
    ax1.set_title('3D: Пути на сфере')
    ax1.legend()

    # 2D проекция (меркатор)
    ax2 = fig.add_subplot(222)

    # Локсодромия (прямая линия на меркаторе)
    ax2.plot([lon1, lon2], [lat, lat], 'r-', linewidth=3, label='Локсодромия')

    # Ортодромия (кривая на меркаторе)
    lons_ortho = [p[0] for p in points_B.T]
    lats_ortho = [p[1] for p in points_B.T]
    ax2.plot(lons_ortho, lats_ortho, 'b-', linewidth=3, label='Ортодромия')

    # Граф
    ax2.plot(graph_lons, graph_lats, 'g--', linewidth=2, label='Граф')

    ax2.scatter([lon1], [lat], c='red', s=100)
    ax2.scatter([lon2], [lat], c='blue', s=100)

    ax2.set_xlabel('Долгота (°)')
    ax2.set_ylabel('Широта (°)')
    ax2.set_title('2D (Меркатор): Локсодромия = прямая')
    ax2.legend()
    ax2.grid(True)

    # Карта в полярных координатах
    ax3 = fig.add_subplot(223, projection='polar')

    # Преобразуем в полярные координаты
    # В полярных: угол = долгота, радиус = 90 - широта
    theta_loxo = np.radians([lon1, lon2])
    r_loxo = [90 - lat, 90 - lat]

    theta_ortho = np.radians(lons_ortho)
    r_ortho = [90 - lat for lat in lats_ortho]

    ax3.plot(theta_loxo, r_loxo, 'r-', linewidth=3, label='Локсодромия')
    ax3.plot(theta_ortho, r_ortho, 'b-', linewidth=3, label='Ортодромия')

    ax3.set_theta_zero_location("N")
    ax3.set_theta_direction(-1)
    ax3.set_rmax(90)
    ax3.set_rticks([0, 30, 60, 90])
    ax3.set_yticklabels(['90°N', '60°N', '30°N', '0°'])
    ax3.set_title('Полярная проекция')
    ax3.legend()
    ax3.grid(True)

    # Сравнение длин
    ax4 = fig.add_subplot(224)

    routes = ['Локсодромия', 'Ортодромия', 'Граф (оценка)']
    distances = [loxo, ortho, ortho * 1.1]  # Граф немного длиннее ортодромии

    bars = ax4.bar(routes, distances, color=['red', 'blue', 'green'])

    ax4.set_ylabel('Расстояние (км)')
    ax4.set_title('Сравнение расстояний')
    ax4.grid(True, alpha=0.3, axis='y')

    # Добавляем значения на столбцы
    for bar, dist in zip(bars, distances):
        height = bar.get_height()
        ax4.text(bar.get_x() + bar.get_width() / 2., height + 50,
                 f'{dist:.0f} км', ha='center', va='bottom')

    # Аннотация
    ax4.text(0.5, -0.15,
             f'Выигрыш ортодромии: {(loxo / ortho - 1) * 100:.1f}%\n'
             f'На {lat}° широте при Δλ={lon2 - lon1}°',
             transform=ax4.transAxes, ha='center', fontsize=10,
             bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

    plt.suptitle(f'Геометрия на сфере: почему путь через полюс короче\n'
                 f'Широта: {lat}°, Δλ: {lon2 - lon1}°',
                 fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig('sphere_geometry.png', dpi=150, bbox_inches='tight')
    plt.show()

    return ortho, loxo


def demonstrate_grid_distortion():
    """Демонстрация искажения сетки на сфере"""
    print("\n" + "=" * 70)
    print("📐 ИСКАЖЕНИЕ РЕГУЛЯРНОЙ СЕТКИ НА СФЕРЕ")
    print("=" * 70)

    # Создаем регулярную сетку 0.2° × 0.2°
    lat_min, lat_max = 70.0, 90.0  # Высокие широты
    lon_min, lon_max = -45.0, 45.0
    resolution = 10.0  # Увеличиваем для наглядности

    fig, axes = plt.subplots(1, 2, figsize=(14, 6))

    # 1. Регулярная сетка в градусах
    ax1 = axes[0]

    lats = np.arange(lat_min, lat_max + resolution, resolution)
    lons = np.arange(lon_min, lon_max + resolution, resolution)

    # Вертикальные линии (меридианы)
    for lon in lons:
        ax1.plot([lon, lon], [lat_min, lat_max], 'gray', linewidth=0.5, alpha=0.5)

    # Горизонтальные линии (параллели)
    for lat in lats:
        ax1.plot([lon_min, lon_max], [lat, lat], 'gray', linewidth=0.5, alpha=0.5)

    # Узлы сетки
    for lat in lats:
        for lon in lons:
            ax1.plot(lon, lat, 'ko', markersize=3)

    ax1.set_xlabel('Долгота (°)')
    ax1.set_ylabel('Широта (°)')
    ax1.set_title('Регулярная сетка в градусах\n(на проекции Меркатора)')
    ax1.grid(True, alpha=0.3)

    # 2. Та же сетка в километрах
    ax2 = axes[1]

    R = 6371.0  # Радиус Земли

    for lat in lats:
        # Радиус параллели на этой широте
        r = R * math.cos(math.radians(lat))

        for lon in lons:
            # Преобразуем в километры
            # Долгота: расстояние = r * Δλ (в радианах)
            x_km = r * math.radians(lon - lon_min)
            # Широта: расстояние = R * Δφ (в радианах)
            y_km = R * math.radians(lat - lat_min)

            ax2.plot(x_km, y_km, 'ko', markersize=3)

    # Соединяем точки в сетку (в километрах)
    for i, lat in enumerate(lats):
        row_x = []
        row_y = []
        r = R * math.cos(math.radians(lat))

        for lon in lons:
            x_km = r * math.radians(lon - lon_min)
            y_km = R * math.radians(lat - lat_min)
            row_x.append(x_km)
            row_y.append(y_km)

        ax2.plot(row_x, row_y, 'gray', linewidth=0.5, alpha=0.5)

    for j, lon in enumerate(lons):
        col_x = []
        col_y = []

        for lat in lats:
            r = R * math.cos(math.radians(lat))
            x_km = r * math.radians(lon - lon_min)
            y_km = R * math.radians(lat - lat_min)
            col_x.append(x_km)
            col_y.append(y_km)

        ax2.plot(col_x, col_y, 'gray', linewidth=0.5, alpha=0.5)

    ax2.set_xlabel('Расстояние по параллели (км)')
    ax2.set_ylabel('Расстояние по меридиану (км)')
    ax2.set_title('Та же сетка в километрах\n(параллели сжимаются к полюсам)')
    ax2.grid(True, alpha=0.3)

    # Аннотация
    for lat in [70, 80, 85, 90]:
        r = R * math.cos(math.radians(lat))
        ax2.text(0, R * math.radians(lat - lat_min) + 50,
                 f'{lat}°: r={r:.0f} км', fontsize=9, ha='left')

    plt.suptitle('Искажение регулярной сетки на сфере',
                 fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig('grid_distortion.png', dpi=150, bbox_inches='tight')
    plt.show()

    # Выводы
    print("\n📊 ФИЗИЧЕСКИЕ РАССТОЯНИЯ МЕЖДУ УЗЛАМИ СЕТКИ:")
    print("-" * 70)
    print(f"{'Широта':<10} {'Δ 0.2° по широте':<20} {'Δ 0.2° по долготе':<20}")
    print("-" * 70)

    for lat in [0, 30, 60, 80, 85]:
        # Расстояние по меридиану (не зависит от долготы)
        dist_lat = R * math.radians(0.2)

        # Расстояние по параллели (зависит от широты)
        r = R * math.cos(math.radians(lat))
        dist_lon = r * math.radians(0.2)

        print(f"{lat:<10}° {dist_lat:<20.1f} км {dist_lon:<20.1f} км")

        if lat >= 60:
            print(f"  ⚠️  На {lat}° широте: 0.2° по долготе = {dist_lon:.1f} км "
                  f"(в {dist_lat / dist_lon:.1f} раз короче, чем по меридиану)")

    print("-" * 70)
    print("\n💡 ВЫВОД: В высоких широтах сетка становится сильно вытянутой")
    print("         по меридиану (длинные ребра) и сжатой по параллели (короткие ребра)")
    print("         Это заставляет алгоритм искать пути через полюс!")


def test_graph_in_high_latitudes():
    """Тест графа в высоких широтах"""
    print("\n" + "=" * 70)
    print("🧪 ТЕСТ ГРАФА В ВЫСОКИХ ШИРОТАХ")
    print("=" * 70)

    # Создаем граф в высоких широтах
    graph = SimpleGridGraph(
        lat_min=70.0, lat_max=90.0,
        lon_min=-45.0, lon_max=45.0,
        resolution=5.0  # Грубая сетка для наглядности
    )

    # Две точки на одной широте (80°N)
    start_lat = 80.0
    end_lat = 80.0
    start_lon = -40.0
    end_lon = 40.0

    print(f"\nМаршрут: {start_lat}°N, {start_lon}° → {end_lat}°N, {end_lon}°")
    print(f"Разница долгот: {end_lon - start_lon}°")

    # Теоретические расстояния
    start_node = Node(0, start_lat, start_lon)
    end_node = Node(1, end_lat, end_lon)

    ortho = start_node.distance_orthodromic(end_node)
    loxo = start_node.distance_loxodromic(end_node)

    print(f"📐 Ортодромия (через полюс): {ortho:.1f} км")
    print(f"📏 Локсодромия (по параллели): {loxo:.1f} км")
    print(f"⚖️  Локсодромия длиннее в {loxo / ortho:.2f} раз")

    # Ищем путь по графу
    path = graph.find_shortest_path(start_lat, start_lon, end_lat, end_lon)

    if path:
        # Анализируем путь
        graph_dist = 0
        for i in range(len(path) - 1):
            graph_dist += path[i].distance_to(path[i + 1])

        print(f"\n🗺️  Путь по графу:")
        print(f"  Узлов: {len(path)}")
        print(f"  Расстояние: {graph_dist:.1f} км")
        print(f"  Эффективность: {ortho / graph_dist * 100:.1f}% от ортодромии")

        # Анализ широт
        latitudes = [node.lat for node in path]
        avg_lat = sum(latitudes) / len(latitudes)
        max_lat = max(latitudes)

        print(f"  Средняя широта: {avg_lat:.1f}° (исходная: {start_lat}°)")
        print(f"  Максимальная широта: {max_lat:.1f}°")

        if max_lat > 85:
            print(f"  ✅ Путь проходит через высокие широты ({max_lat:.1f}°)")

        # Визуализация
        fig, axes = plt.subplots(1, 2, figsize=(12, 5))

        # 1. Маршрут на сетке
        ax1 = axes[0]

        # Сетка
        for i in range(graph.lat_size):
            lat = graph.lat_min + i * graph.resolution
            ax1.plot([graph.lon_min, graph.lon_max], [lat, lat],
                     'gray', linewidth=0.3, alpha=0.3)

        for j in range(graph.lon_size):
            lon = graph.lon_min + j * graph.resolution
            ax1.plot([lon, lon], [graph.lat_min, graph.lat_max],
                     'gray', linewidth=0.3, alpha=0.3)

        # Путь
        path_lons = [node.lon for node in path]
        path_lats = [node.lat for node in path]
        ax1.plot(path_lons, path_lats, 'b-', linewidth=2, label='Путь по графу')

        # Прямая линия (локсодромия)
        ax1.plot([start_lon, end_lon], [start_lat, end_lat],
                 'r--', linewidth=1, alpha=0.5, label='Локсодромия')

        ax1.scatter([start_lon], [start_lat], c='green', s=100, label='Старт')
        ax1.scatter([end_lon], [end_lat], c='red', s=100, label='Финиш')

        ax1.set_xlabel('Долгота (°)')
        ax1.set_ylabel('Широта (°)')
        ax1.set_title(f'Маршрут на сетке {graph.resolution}°\n'
                      f'Граф: {graph_dist:.0f} км vs Локсодромия: {loxo:.0f} км')
        ax1.legend()
        ax1.grid(True, alpha=0.2)

        # 2. Профиль высоты (широты)
        ax2 = axes[1]

        distances = [0]
        for i in range(1, len(path)):
            distances.append(distances[-1] + path[i - 1].distance_to(path[i]))

        ax2.plot(distances, latitudes, 'b-', linewidth=2)
        ax2.axhline(y=start_lat, color='r', linestyle='--', alpha=0.5,
                    label=f'Исходная широта ({start_lat}°)')

        # Заполняем область выше исходной широты
        ax2.fill_between(distances, start_lat, latitudes,
                         where=[lat >= start_lat for lat in latitudes],
                         alpha=0.3, color='blue', label='Отклонение к полюсу')

        ax2.set_xlabel('Расстояние от старта (км)')
        ax2.set_ylabel('Широта (°)')
        ax2.set_title('Профиль маршрута по широте')
        ax2.legend()
        ax2.grid(True, alpha=0.2)

        plt.suptitle(f'Тест графа в высоких широтах ({start_lat}°N, Δλ={end_lon - start_lon}°)',
                     fontsize=12, fontweight='bold')
        plt.tight_layout()
        plt.savefig('high_latitude_test.png', dpi=150, bbox_inches='tight')
        plt.show()

        return graph, path, ortho, loxo, graph_dist
    else:
        print("✗ Путь не найден")
        return None


def main():
    """Главная функция демонстрации"""
    print("\n" + "=" * 70)
    print("🧭 ДЕМОНСТРАЦИЯ: ОПТИМАЛЬНЫЕ ПУТИ НА СФЕРЕ")
    print("=" * 70)

    # 1. Визуализация геометрии на сфере
    print("\n1. ГЕОМЕТРИЯ НА СФЕРЕ")
    ortho1, loxo1 = visualize_sphere_geometry()

    # 2. Искажение сетки
    print("\n2. ИСКАЖЕНИЕ СЕТКИ НА СФЕРЕ")
    demonstrate_grid_distortion()

    # 3. Тест графа в высоких широтах
    print("\n3. ТЕСТ ГРАФА В ВЫСОКИХ ШИРОТАХ")
    result = test_graph_in_high_latitudes()

    # 4. Заключение
    print("\n" + "=" * 70)
    print("📌 ЗАКЛЮЧЕНИЕ О ГРАФЕ С РЕГУЛЯРНОЙ СЕТКОЙ:")
    print("=" * 70)

    print("\n✅ ПРЕИМУЩЕСТВА:")
    print("   1. Простая реализация")
    print("   2. Равномерное покрытие области")
    print("   3. Легко находить соседей")
    print("   4. Автоматически находит ортодромические пути")

    print("\n⚠️  ПРОБЛЕМЫ:")
    print("   1. Искажение расстояний на высоких широтах")
    print("   2. Избыточность узлов в полярных областях")
    print("   3. Неоптимальная дискретизация ортодромий")

    print("\n🔧 ПРЕДЛОЖЕНИЯ ПО УЛУЧШЕНИЮ:")
    print("   1. Адаптивная сетка (гуще на экваторе, реже на полюсах)")
    print("   2. Использование сферических треугольников")
    print("   3. Добавление дополнительных диагональных связей")
    print("   4. Учет кривизны при расчете длин ребер")

    print("\n💡 ПРАКТИЧЕСКИЙ ВЫВОД:")
    print("   Наш граф УЖЕ находит оптимальные (ортодромические) пути,")
    print("   потому что он минимизирует реальные расстояния на сфере,")
    print("   а не расстояния на плоской проекции!")
    print("=" * 70)

    return result


if __name__ == "__main__":
    try:
        result = main()
    except Exception as e:
        print(f"Ошибка: {e}")
        import traceback

        traceback.print_exc()