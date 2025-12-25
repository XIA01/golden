"""
GÖDEL v3 - Graph Generator (Mejora 4 & 5)

Genera gráficas automáticas desde benchmark.json y crea dashboard HTML simple.
"""

import json
import os
from pathlib import Path
from typing import Optional

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False

try:
    import matplotlib
    matplotlib.use('Agg')  # Non-interactive backend
    import matplotlib.pyplot as plt
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False
    print("⚠️  matplotlib no instalado (gráficas deshabilitadas)")


class GraphGenerator:
    """Genera gráficas observables desde benchmark.json (Mejora 4)"""

    def __init__(self, project_dir: Path):
        self.project_dir = Path(project_dir)
        self.benchmark_file = self.project_dir / "benchmark.json"
        self.graphs_dir = self.project_dir / "graphs"
        self.graphs_dir.mkdir(exist_ok=True)

    def load_benchmark(self) -> Optional[dict]:
        """Carga benchmark.json"""
        if not self.benchmark_file.exists():
            return None
        with open(self.benchmark_file) as f:
            return json.load(f)

    def generate_graphs(self) -> bool:
        """
        Genera gráficas desde benchmark.json
        Retorna True si se generaron éxitosamente
        """
        if not HAS_MATPLOTLIB:
            return False

        benchmark = self.load_benchmark()
        if not benchmark or not benchmark.get("generations"):
            return False

        try:
            self._generate_time_graph(benchmark)
            self._generate_improvement_graph(benchmark)
            # NUEVO en v4: Gráfica de tendencia predictiva
            self._generate_trend_graph(benchmark)
            return True
        except Exception as e:
            print(f"⚠️  Error generando gráficas: {e}")
            return False

    def _generate_time_graph(self, benchmark: dict):
        """Gráfica: Tiempo (ms) vs Generación"""
        generations = benchmark["generations"]
        if not generations:
            return

        gens = [g["gen"] for g in generations]
        times = [g["time_ms"] for g in generations]
        baseline = benchmark.get("baseline_time_ms", times[0] if times else 0)

        plt.figure(figsize=(10, 6))
        plt.plot(gens, times, "b-o", linewidth=2, markersize=8, label="Mejor tiempo")
        plt.axhline(y=baseline, color="r", linestyle="--", linewidth=2, label="Baseline")

        plt.xlabel("Generación", fontsize=12, fontweight="bold")
        plt.ylabel("Tiempo (ms)", fontsize=12, fontweight="bold")
        plt.title("Tiempo vs Generación", fontsize=14, fontweight="bold")
        plt.grid(True, alpha=0.3)
        plt.legend(fontsize=10)
        plt.tight_layout()

        graph_path = self.graphs_dir / "time_vs_generation.png"
        plt.savefig(graph_path, dpi=100)
        plt.close()

    def _generate_improvement_graph(self, benchmark: dict):
        """Gráfica: Mejora Acumulada vs Generación"""
        generations = benchmark["generations"]
        if not generations:
            return

        baseline = benchmark.get("baseline_time_ms", 1)
        if baseline == 0:
            baseline = 1

        gens = [g["gen"] for g in generations]
        # Calcular mejora acumulada: (baseline - time) / baseline * 100
        improvements = [
            ((baseline - g["time_ms"]) / baseline) * 100
            for g in generations
        ]

        plt.figure(figsize=(10, 6))
        plt.plot(gens, improvements, "g-o", linewidth=2, markersize=8)
        plt.axhline(y=0, color="k", linestyle="-", linewidth=0.5)
        plt.fill_between(gens, 0, improvements, alpha=0.3, color="green")

        plt.xlabel("Generación", fontsize=12, fontweight="bold")
        plt.ylabel("Mejora (%)", fontsize=12, fontweight="bold")
        plt.title("Mejora Acumulada", fontsize=14, fontweight="bold")
        plt.grid(True, alpha=0.3)
        plt.tight_layout()

        graph_path = self.graphs_dir / "improvement_accumulated.png"
        plt.savefig(graph_path, dpi=100)
        plt.close()

    def _generate_trend_graph(self, benchmark: dict):
        """NUEVO en v4: Gráfica de Mejora Reciente con Proyección Predictiva"""
        generations = benchmark["generations"]
        if not generations or len(generations) < 2:
            return

        # Tomar últimas 10 generaciones para trend (o menos si no hay 10)
        recent_gens = generations[-10:] if len(generations) > 10 else generations
        baseline = benchmark.get("baseline_time_ms", 1)
        if baseline == 0:
            baseline = 1

        gens_nums = [g["gen"] for g in recent_gens]
        improvements = [
            ((baseline - g["time_ms"]) / baseline) * 100
            for g in recent_gens
        ]

        # Si tenemos numpy, calcular tendencia y proyección
        projection_html_data = ""
        if HAS_NUMPY and len(gens_nums) >= 2:
            try:
                # Calcular polinomio de grado 1 (línea) para tendencia
                x_data = np.array(gens_nums, dtype=float)
                y_data = np.array(improvements, dtype=float)
                z = np.polyfit(x_data, y_data, 1)  # Polinomio grado 1
                p = np.poly1d(z)

                # Proyectar 3 generaciones adelante
                last_gen = gens_nums[-1]
                future_gens = [last_gen + 1, last_gen + 2, last_gen + 3]
                future_improvements = [p(g) for g in future_gens]

                # Crear datos para línea de tendencia en el gráfico
                trend_line = [p(g) for g in gens_nums]
                projection_values = future_improvements
            except:
                projection_values = None
        else:
            projection_values = None

        # Generar gráfica
        plt.figure(figsize=(10, 6))

        # Línea de mejora actual
        plt.plot(gens_nums, improvements, "b-o", linewidth=2, markersize=8, label="Mejora Reciente")

        # Línea de tendencia si está disponible
        if projection_values is not None:
            trend_x = np.array(gens_nums, dtype=float)
            trend_y = np.array([p(g) for g in trend_x], dtype=float)
            plt.plot(trend_x, trend_y, "r--", linewidth=2, alpha=0.7, label="Tendencia")

            # Proyección futura
            future_gen_nums = [last_gen + 1, last_gen + 2, last_gen + 3]
            future_x = [gens_nums[-1]] + future_gen_nums
            future_y = [improvements[-1]] + projection_values
            plt.plot(future_x, future_y, "g:", linewidth=2, marker="s", markersize=6,
                    alpha=0.7, label="Proyección (+3 gens)")

            # Banda de confianza basada en varianza
            variance = benchmark.get("convergence", {}).get("variance_history", [])
            if variance:
                avg_var = sum(variance) / len(variance)
                confidence = np.sqrt(avg_var) * 2  # 2 sigma
                plt.fill_between(trend_x, trend_y - confidence, trend_y + confidence,
                               alpha=0.15, color="red", label=f"Confianza (±{confidence:.1f}%)")

        plt.axhline(y=0, color="k", linestyle="-", linewidth=0.5)
        plt.xlabel("Generación", fontsize=12, fontweight="bold")
        plt.ylabel("Mejora (%)", fontsize=12, fontweight="bold")
        plt.title("Mejora Reciente + Proyección", fontsize=14, fontweight="bold")
        plt.grid(True, alpha=0.3)
        plt.legend(fontsize=10, loc="best")
        plt.tight_layout()

        graph_path = self.graphs_dir / "trend_projection.png"
        plt.savefig(graph_path, dpi=100)
        plt.close()


class DashboardGenerator:
    """Genera dashboard HTML simple (Mejora 5)"""

    def __init__(self, project_dir: Path):
        self.project_dir = Path(project_dir)
        self.benchmark_file = self.project_dir / "benchmark.json"
        self.graphs_dir = self.project_dir / "graphs"
        self.dashboard_file = self.project_dir / "dashboard.html"

    def load_benchmark(self) -> Optional[dict]:
        """Carga benchmark.json"""
        if not self.benchmark_file.exists():
            return None
        with open(self.benchmark_file) as f:
            return json.load(f)

    def _calculate_system_observation(self, benchmark: dict) -> dict:
        """NUEVO en v4: Calcula métricas de observación del sistema para el dashboard"""
        convergence = benchmark.get("convergence", {})
        last_improvements = convergence.get("last_improvements", [])
        variance_history = convergence.get("variance_history", [])

        result = {
            "trend": "Mejorando",  # Default
            "stability": "Media",
            "projection": "N/A"
        }

        # Calcular tendencia
        if len(last_improvements) >= 3:
            recent_avg = sum(last_improvements) / len(last_improvements)
            if recent_avg < 0.5:
                result["trend"] = "Convergiendo"
            elif recent_avg < 1.5:
                result["trend"] = "Estancada"
            else:
                result["trend"] = "Mejorando"

            # Proyección simplificada
            if HAS_NUMPY and len(last_improvements) >= 2:
                try:
                    x = np.array(list(range(len(last_improvements))), dtype=float)
                    y = np.array(last_improvements, dtype=float)
                    z = np.polyfit(x, y, 1)
                    p = np.poly1d(z)
                    future_3 = sum([p(len(last_improvements) + i) for i in range(1, 4)]) / 3
                    result["projection"] = f"{future_3:+.1f}%"
                except:
                    result["projection"] = "N/A"

        # Calcular estabilidad basada en varianza
        if variance_history:
            avg_var = sum(variance_history) / len(variance_history)
            if avg_var > 5:
                result["stability"] = "Alta"
            elif avg_var > 1:
                result["stability"] = "Media"
            else:
                result["stability"] = "Baja"

        return result

    def generate_dashboard(self) -> Optional[Path]:
        """
        Genera dashboard.html simple
        Retorna ruta del archivo si fue exitoso
        """
        benchmark = self.load_benchmark()
        if not benchmark:
            return None

        html = self._build_html(benchmark)
        with open(self.dashboard_file, "w") as f:
            f.write(html)

        return self.dashboard_file

    def _build_html(self, benchmark: dict) -> str:
        """Construye HTML del dashboard"""
        project_name = benchmark.get("project", "Proyecto")
        baseline = benchmark.get("baseline_time_ms", "N/A")
        best = benchmark.get("best_time_ms", "N/A")
        improvement = benchmark.get("total_improvement", "0%")
        generations = benchmark.get("generations", [])

        # NUEVO en v4: Observación del sistema
        system_obs = self._calculate_system_observation(benchmark)

        # Tabla de generaciones
        table_rows = ""
        for gen in generations:
            model = gen.get("model", "unknown")
            winner = gen.get("winner", "-")
            time_ms = gen.get("time_ms", "-")
            improv = gen.get("improvement", "-")
            table_rows += f"""
            <tr>
                <td>{gen['gen']}</td>
                <td>{winner}</td>
                <td>{time_ms}</td>
                <td>{improv}</td>
                <td>{model}</td>
            </tr>
            """

        # Verificar si existen gráficas
        time_graph_exists = (self.graphs_dir / "time_vs_generation.png").exists()
        improvement_graph_exists = (
            self.graphs_dir / "improvement_accumulated.png"
        ).exists()
        # NUEVO en v4: Gráfica de tendencia predictiva
        trend_graph_exists = (self.graphs_dir / "trend_projection.png").exists()

        # NUEVO en v4: HTML de observación del sistema
        observation_html = f"""
        <div class="observation-section">
            <h2 style="margin-bottom: 20px; color: #333;">🔍 Observación del Sistema (v4)</h2>
            <div class="stats" style="margin-top: 15px;">
                <div class="stat">
                    <div class="stat-label">Tendencia</div>
                    <div class="stat-value" style="color: #667eea;">{system_obs['trend']}</div>
                </div>
                <div class="stat">
                    <div class="stat-label">Proyección (+3 gens)</div>
                    <div class="stat-value" style="color: #667eea;">{system_obs['projection']}</div>
                </div>
                <div class="stat">
                    <div class="stat-label">Estabilidad</div>
                    <div class="stat-value" style="color: #667eea;">{system_obs['stability']}</div>
                </div>
            </div>
        </div>
        """

        graphs_html = ""
        if time_graph_exists:
            graphs_html += """
            <div class="graph-container">
                <h3>📊 Tiempo vs Generación</h3>
                <img src="graphs/time_vs_generation.png" alt="Tiempo vs Generación" />
            </div>
            """
        if improvement_graph_exists:
            graphs_html += """
            <div class="graph-container">
                <h3>📈 Mejora Acumulada</h3>
                <img src="graphs/improvement_accumulated.png" alt="Mejora Acumulada" />
            </div>
            """
        # NUEVO en v4: Gráfica de tendencia predictiva
        if trend_graph_exists:
            graphs_html += """
            <div class="graph-container">
                <h3>📉 Mejora Reciente + Proyección</h3>
                <img src="graphs/trend_projection.png" alt="Tendencia y Proyección" />
            </div>
            """

        html = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>GÖDEL v3 - {project_name}</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
        }}
        header {{
            background: white;
            border-radius: 8px;
            padding: 30px;
            margin-bottom: 20px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }}
        h1 {{
            color: #333;
            font-size: 2em;
            margin-bottom: 10px;
        }}
        .stats {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 20px;
            margin-top: 20px;
        }}
        .stat {{
            background: #f5f5f5;
            padding: 15px;
            border-radius: 6px;
            text-align: center;
        }}
        .stat-label {{
            font-size: 0.85em;
            color: #666;
            margin-bottom: 5px;
        }}
        .stat-value {{
            font-size: 1.5em;
            font-weight: bold;
            color: #667eea;
        }}
        .observation-section {{
            background: white;
            border-radius: 8px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }}
        .graphs {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
            gap: 20px;
            margin: 20px 0;
        }}
        .graph-container {{
            background: white;
            border-radius: 8px;
            padding: 20px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }}
        .graph-container h3 {{
            color: #333;
            margin-bottom: 15px;
            font-size: 1.1em;
        }}
        .graph-container img {{
            width: 100%;
            height: auto;
            border-radius: 4px;
        }}
        .table-container {{
            background: white;
            border-radius: 8px;
            padding: 20px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
        }}
        th {{
            background: #667eea;
            color: white;
            padding: 12px;
            text-align: left;
            font-weight: 600;
        }}
        td {{
            padding: 12px;
            border-bottom: 1px solid #eee;
        }}
        tr:hover {{
            background: #f9f9f9;
        }}
        footer {{
            text-align: center;
            color: white;
            margin-top: 40px;
            font-size: 0.9em;
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🚀 GÖDEL v3: {project_name}</h1>
            <div class="stats">
                <div class="stat">
                    <div class="stat-label">Baseline</div>
                    <div class="stat-value">{baseline} ms</div>
                </div>
                <div class="stat">
                    <div class="stat-label">Mejor Tiempo</div>
                    <div class="stat-value">{best} ms</div>
                </div>
                <div class="stat">
                    <div class="stat-label">Mejora Total</div>
                    <div class="stat-value">{improvement}</div>
                </div>
                <div class="stat">
                    <div class="stat-label">Generaciones</div>
                    <div class="stat-value">{len(generations)}</div>
                </div>
            </div>
        </header>

        {observation_html}

        <div class="graphs">
            {graphs_html if graphs_html else '<div style="color: white; padding: 20px;">⏳ Gráficas se generarán al terminar evolución</div>'}
        </div>

        <div class="table-container">
            <h2 style="margin-bottom: 20px; color: #333;">📋 Historial de Generaciones</h2>
            <table>
                <thead>
                    <tr>
                        <th>Gen</th>
                        <th>Estrategia</th>
                        <th>Tiempo (ms)</th>
                        <th>Mejora</th>
                        <th>Modelo</th>
                    </tr>
                </thead>
                <tbody>
                    {table_rows if table_rows else '<tr><td colspan="5" style="text-align: center; color: #999;">Sin generaciones aún</td></tr>'}
                </tbody>
            </table>
        </div>

        <footer>
            <p>GÖDEL v3 - Framework Experimental Observable | Generado automáticamente</p>
        </footer>
    </div>
</body>
</html>
"""
        return html
