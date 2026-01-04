"""
Визуализация графа и маршрутов
"""

import matplotlib.pyplot as plt
import numpy as np
from typing import List, Optional
from core.simpl_graph_builder1 import SimpleGridGraph, Node


def plot_graph(graph: SimpleGridGraph,
               path: Optional[List[Node]] = None,
               show_all_nodes: bool = False,
               filename: str = "graph_plot.png"):
    """
    Визуализирует граф и путь

    Args:
        graph: граф для визуализации
        path: путь для выделения (опционально)
        show_all_nodes: показывать все узлы (может быть много)
        filename: имя файла для сохранения
    """
    print(f"\nВизуализация графа...")

    fig, axes = plt.subplots(1, 2, figsize=(14, 6))

    # 1. Карта узлов и ребер
    ax1 = axes[0]
    ax1.set_title("Структура графа", fontsize=12)

    if show_all_nodes:
        # Показываем все узлы
        for node in graph.nodes:
            ax1.plot(node.lon, node.lat, 'bo', markersize=2, alpha=0.3)
    else:
        # Показываем только границу сетки
        lats = np.linspace(graph.lat_min, graph.lat_max, graph.lat_size)
        lons = np.linspace(graph.lon_min, graph.lon_max, graph.lon_size)

        # Вертикальные линии
        for lon in lons:
            ax1.plot([lon, lon], [graph.lat_min, graph.lat_max],
                     'gray', linewidth=0.5, alpha=0.3)

        # Горизонтальные линии
        for lat in lats:
            ax1.plot([graph.lon_min, graph.lon_max], [lat, lat],
                     'gray', linewidth=0.5, alpha=0.3)

        # Углы сетки
        corners = [
            (graph.lat_min, graph.lon_min),
            (graph.lat_min, graph.lon_max),
            (graph.lat_max, graph.lon_min),
            (graph.lat_max, graph.lon_max)
        ]
        for lat, lon in corners:
            ax1.plot(lon, lat, 'ro', markersize=6)

    ax1.set_xlabel('Долгота (°)', fontsize=10)
    ax1.set_ylabel('Широта (°)', fontsize=10)
    ax1.grid(True, alpha=0.2)

    # 2. Маршрут
    ax2 = axes[1]
    ax2.set_title("Маршрут", fontsize=12)

    # Границы области
    ax2.plot([graph.lon_min, graph.lon_max, graph.lon_max, graph.lon_min, graph.lon_min],
             [graph.lat_min, graph.lat_min, graph.lat_max, graph.lat_max, graph.lat_min],
             'k-', linewidth=1)

    if path:
        # Рисуем путь
        path_lons = [node.lon for node in path]
        path_lats = [node.lat for node in path]

        ax2.plot(path_lons, path_lats, 'b-', linewidth=2, alpha=0.7, label='Маршрут')

        # Старт и финиш
        ax2.plot(path_lons[0], path_lats[0], 'go', markersize=10,
                 label=f'Старт ({path[0].lat:.1f}°, {path[0].lon:.1f}°)')
        ax2.plot(path_lons[-1], path_lats[-1], 'ro', markersize=10,
                 label=f'Финиш ({path[-1].lat:.1f}°, {path[-1].lon:.1f}°)')

        # Подсчитываем расстояние
        total_dist = 0
        for i in range(len(path) - 1):
            total_dist += path[i].distance_to(path[i + 1])

        ax2.text(0.02, 0.98, f'Длина пути: {total_dist:.1f} км\nУзлов: {len(path)}',
                 transform=ax2.transAxes, fontsize=10,
                 verticalalignment='top',
                 bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))

        ax2.legend(loc='lower left', fontsize=9)

    # Сетка узлов (разреженно)
    step_lat = max(1, graph.lat_size // 10)
    step_lon = max(1, graph.lon_size // 10)

    for i in range(0, graph.lat_size, step_lat):
        for j in range(0, graph.lon_size, step_lon):
            node_id = graph.node_grid[i, j]
            if node_id != -1:
                node = graph.nodes[node_id]
                ax2.plot(node.lon, node.lat, 'k.', markersize=1, alpha=0.5)

    ax2.set_xlabel('Долгота (°)', fontsize=10)
    ax2.set_ylabel('Широта (°)', fontsize=10)
    ax2.grid(True, alpha=0.2)

    # Общая информация
    plt.suptitle(f'Граф океанской маршрутизации\n'
                 f'Область: {graph.lat_min}°-{graph.lat_max}° с.ш., '
                 f'{graph.lon_min}°-{graph.lon_max}° в.д. | '
                 f'Разрешение: {graph.resolution}°',
                 fontsize=11)

    plt.tight_layout()
    plt.savefig(filename, dpi=150, bbox_inches='tight')
    print(f"График сохранен как {filename}")
    plt.show()

#криво работает
def plot_graph_detailed(graph: SimpleGridGraph,
                        max_nodes_to_plot: int = 500):
    """
    Детальная визуализация с узлами и ребрами

    Args:
        graph: граф для визуализации
        max_nodes_to_plot: максимальное количество узлов для отрисовки
    """
    print(f"\nДетальная визуализация графа...")

    if len(graph.nodes) > max_nodes_to_plot:
        print(f"Слишком много узлов ({len(graph.nodes)}). Рисую упрощенную версию.")
        plot_graph(graph)
        return

    fig, ax = plt.subplots(figsize=(10, 8))

    # 1. Рисуем ребра
    print("Отрисовка ребер...")
    edge_count = 0
    for node_id in range(len(graph.nodes)):
        for neighbor_id, _ in graph.adjacency[node_id]:
            # Рисуем каждое ребро один раз
            if node_id < neighbor_id:
                node1 = graph.nodes[node_id]
                node2 = graph.nodes[neighbor_id]
                ax.plot([node1.lon, node2.lon], [node1.lat, node2.lat],
                        'gray', linewidth=0.3, alpha=0.3)
                edge_count += 1

    print(f"  Отрисовано {edge_count} ребер")

    # 2. Рисуем узлы
    print("Отрисовка узлов...")
    for node in graph.nodes:
        ax.plot(node.lon, node.lat, 'bo', markersize=3, alpha=0.6)

    # 3. Границы области
    ax.plot([graph.lon_min, graph.lon_max, graph.lon_max, graph.lon_min, graph.lon_min],
            [graph.lat_min, graph.lat_min, graph.lat_max, graph.lat_max, graph.lat_min],
            'k-', linewidth=2, label='Граница области')

    # 4. Информация
    ax.set_xlabel('Долгота (°)', fontsize=11)
    ax.set_ylabel('Широта (°)', fontsize=11)
    ax.set_title(f'Граф океанской маршрутизации\n'
                 f'Узлов: {len(graph.nodes)} | '
                 f'Область: {graph.lat_min}°-{graph.lat_max}° с.ш., '
                 f'{graph.lon_min}°-{graph.lon_max}° в.д.',
                 fontsize=12)

    ax.grid(True, alpha=0.2)
    ax.legend()

    plt.tight_layout()
    plt.savefig('graph_detailed.png', dpi=150, bbox_inches='tight')
    print("Детальный график сохранен как graph_detailed.png")
    plt.show()