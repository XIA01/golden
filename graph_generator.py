"""
GÖDEL v3 - Graph Generator (Mejora 4 & 5)

Genera gráficas automáticas desde benchmark.json y crea dashboard HTML simple.
"""

import json
import os
from pathlib import Path
from typing import Optional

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
