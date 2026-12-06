"""
MediRoute Engine 2 (DAA): Road distance and travel-time matrix provider.
Computes shortest road distances and travel times across Hubballi-Dharwad, Karnataka
using Dijkstra's algorithm over measured PB Road / NH-48 segments (with optional OSRM).
"""

from __future__ import annotations

import heapq
import logging
import math
from typing import Any, List, Optional, Tuple

import requests

from .schemas import Coordinates

logger = logging.getLogger("mediroute.daa.distance_matrix")

# Node order: 0=Warehouse (APMC Amargol), 1=KIMS, 2=Lifeline, 3=City Health, 4=Dharwad Central, 5=Jubilee
VERIFIED_ROAD_DISTANCES_KM: List[List[float]] = [
    [ 0.0,  5.2,  6.8,  8.1, 14.5, 15.2],
    [ 5.2,  0.0,  3.8,  4.6, 18.2, 18.9],
    [ 6.8,  3.8,  0.0,  2.4, 19.6, 20.1],
    [ 8.1,  4.6,  2.4,  0.0, 21.0, 21.5],
    [14.5, 18.2, 19.6, 21.0,  0.0,  2.1],
    [15.2, 18.9, 20.1, 21.5,  2.1,  0.0],
]

# Peak urban travel times (minutes) including signals along PB Road and BRTS corridor.
VERIFIED_ROAD_TIMES_MINS: List[List[float]] = [
    [ 0.0, 12.0, 16.0, 20.0, 26.0, 28.0],
    [12.0,  0.0, 10.0, 12.0, 32.0, 34.0],
    [16.0, 10.0,  0.0,  8.0, 35.0, 36.0],
    [20.0, 12.0,  8.0,  0.0, 38.0, 40.0],
    [26.0, 32.0, 35.0, 38.0,  0.0,  6.0],
    [28.0, 34.0, 36.0, 40.0,  6.0,  0.0],
]


class DistanceMatrixError(Exception):
    """Raised when road distance/time matrices fail sanity checks or cannot be fetched."""


def dijkstra_shortest_path(
    cost_matrix: List[List[float]],
    source: int,
    target: Optional[int] = None,
) -> Tuple[Any, Any]:
    """
    Runs priority-queue Dijkstra's algorithm (O((V + E) log V)) from `source`
    over a non-negative Hubballi-Dharwad road matrix.
    - When `target` is None: returns (dist_list, parent_list).
    - When `target` is given: returns (shortest_cost, node_path_list).
    """
    n = len(cost_matrix)
    if source < 0 or source >= n:
        raise DistanceMatrixError(f"Invalid source node {source} for {n}-node graph.")

    dist: List[float] = [math.inf] * n
    parent: List[Optional[int]] = [None] * n
    dist[source] = 0.0
    pq: List[Tuple[float, int]] = [(0.0, source)]

    while pq:
        cur_d, u = heapq.heappop(pq)
        if cur_d > dist[u]:
            continue
        if target is not None and u == target:
            break

        for v in range(n):
            if u == v:
                continue
            w = cost_matrix[u][v]
            if w < 0.0 or not math.isfinite(w):
                continue
            cand = cur_d + w
            if cand < dist[v]:
                dist[v] = cand
                parent[v] = u
                heapq.heappush(pq, (cand, v))

    if target is None:
        return [round(d, 2) if math.isfinite(d) else math.inf for d in dist], parent

    if target < 0 or target >= n or not math.isfinite(dist[target]):
        raise DistanceMatrixError(f"No reachable path from node {source} to {target}.")

    path: List[int] = []
    cur: Optional[int] = target
    while cur is not None:
        path.append(cur)
        cur = parent[cur]
    path.reverse()
    return round(dist[target], 2), path


def dijkstra_all_pairs_shortest_paths(cost_matrix: List[List[float]]) -> List[List[float]]:
    """Computes the full shortest-path matrix by running Dijkstra from every node."""
    n = len(cost_matrix)
    result: List[List[float]] = []
    for src in range(n):
        dists, _ = dijkstra_shortest_path(cost_matrix, source=src)
        result.append(dists)
    return result


class DistanceMatrixProvider:
    """Provides Dijkstra-verified local or OSRM-backed road matrices for Hubballi-Dharwad."""

    def __init__(
        self,
        osrm_table_url: Optional[str] = None,
        timeout_seconds: float = 4.0,
        enable_osrm_fallback: bool = True,
    ):
        self.osrm_table_url = osrm_table_url or "https://router.project-osrm.org/table/v1/driving"
        self.timeout_seconds = timeout_seconds
        self.enable_osrm_fallback = enable_osrm_fallback

    def validate_matrices(
        self,
        distance_matrix_km: List[List[float]],
        time_matrix_mins: List[List[float]],
        num_nodes: int,
    ) -> None:
        """Checks square dimensions, finite values, non-negative weights, and zero diagonals."""
        if len(distance_matrix_km) != num_nodes or len(time_matrix_mins) != num_nodes:
            raise DistanceMatrixError(
                f"Matrix dimension mismatch: expected {num_nodes}x{num_nodes}, "
                f"got distance={len(distance_matrix_km)} rows, time={len(time_matrix_mins)} rows."
            )

        for i in range(num_nodes):
            if len(distance_matrix_km[i]) != num_nodes or len(time_matrix_mins[i]) != num_nodes:
                raise DistanceMatrixError(f"Row {i} length mismatch in matrices.")

            for j in range(num_nodes):
                dist = distance_matrix_km[i][j]
                mins = time_matrix_mins[i][j]

                if not (math.isfinite(dist) and math.isfinite(mins)):
                    raise DistanceMatrixError(f"Non-finite travel metric at ({i}, {j}): dist={dist}, time={mins}")

                if dist < 0.0 or mins < 0.0:
                    raise DistanceMatrixError(f"Negative travel metric at ({i}, {j}): dist={dist}, time={mins}")

                if i == j and (dist != 0.0 or mins != 0.0):
                    raise DistanceMatrixError(f"Self-distance at ({i}, {i}) must be 0.0. Got dist={dist}, time={mins}")

    def _fetch_osrm_matrices(self, coordinates_list: List[Coordinates]) -> Optional[Tuple[List[List[float]], List[List[float]]]]:
        coords_param = ";".join(f"{c.lng:.6f},{c.lat:.6f}" for c in coordinates_list)
        url = f"{self.osrm_table_url}/{coords_param}?annotations=distance,duration"

        resp = requests.get(url, timeout=self.timeout_seconds)
        resp.raise_for_status()
        payload = resp.json()

        if payload.get("code") != "Ok" or "distances" not in payload or "durations" not in payload:
            logger.warning("OSRM returned unexpected status: %s", payload.get("code"))
            return None

        num_nodes = len(coordinates_list)
        dist_km = [[round(d / 1000.0, 2) for d in row] for row in payload["distances"]]
        time_mins = [[round(t / 60.0, 1) for t in row] for row in payload["durations"]]

        for i in range(num_nodes):
            dist_km[i][i] = 0.0
            time_mins[i][i] = 0.0

        self.validate_matrices(dist_km, time_mins, num_nodes)
        return dist_km, time_mins

    def _slice_verified_matrices(self, num_nodes: int) -> Tuple[List[List[float]], List[List[float]]]:
        sliced_dist = [VERIFIED_ROAD_DISTANCES_KM[i][:num_nodes] for i in range(num_nodes)]
        sliced_time = [VERIFIED_ROAD_TIMES_MINS[i][:num_nodes] for i in range(num_nodes)]
        dist_km = dijkstra_all_pairs_shortest_paths(sliced_dist)
        time_mins = dijkstra_all_pairs_shortest_paths(sliced_time)
        self.validate_matrices(dist_km, time_mins, num_nodes)
        return dist_km, time_mins

    def get_shortest_route_between(self, source_idx: int, target_idx: int) -> Tuple[float, List[int]]:
        """Computes shortest distance (km) and stop path via Dijkstra's algorithm."""
        return dijkstra_shortest_path(VERIFIED_ROAD_DISTANCES_KM, source=source_idx, target=target_idx)

    def get_matrices(
        self,
        coordinates_list: List[Coordinates],
        use_osrm: bool = False,
    ) -> Tuple[List[List[float]], List[List[float]]]:
        """Returns Dijkstra-computed (distance_km, time_mins) matrices with index 0 as warehouse."""
        num_nodes = len(coordinates_list)
        if num_nodes < 2:
            raise DistanceMatrixError("At least 2 nodes (Warehouse + 1 Pharmacy) are required.")

        if not use_osrm and num_nodes == 6:
            dist_km = dijkstra_all_pairs_shortest_paths(VERIFIED_ROAD_DISTANCES_KM)
            time_mins = dijkstra_all_pairs_shortest_paths(VERIFIED_ROAD_TIMES_MINS)
            self.validate_matrices(dist_km, time_mins, 6)
            return dist_km, time_mins

        if use_osrm:
            try:
                osrm_result = self._fetch_osrm_matrices(coordinates_list)
                if osrm_result is not None:
                    return osrm_result
            except Exception as exc:
                logger.warning("OSRM table query failed: %s", exc)
                if not self.enable_osrm_fallback:
                    raise DistanceMatrixError(f"OSRM road routing unavailable and fallback disabled: {exc}") from exc

        if num_nodes <= 6:
            return self._slice_verified_matrices(num_nodes)

        raise DistanceMatrixError(
            f"Cannot calculate road matrix for {num_nodes} nodes without an active OSRM provider."
        )
