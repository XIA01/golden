"""
GÖDEL v2: Sistema de Evolución Infinita de Código

Características:
✓ Proyectos independientes con carpetas dedicadas
✓ Evolución acumulativa (cada generación parte de la mejor anterior)
✓ Historial completo y persistente
✓ Benchmarking automático
✓ Interfaz interactiva mejorada
✓ Colores en terminal
✓ Mostrar código ganador
✓ Meta-optimización de prompts
"""

import os
import json
import time
import inspect
import shutil
import sys
from pathlib import Path
from typing import Callable, Optional, List, Tuple, Dict
import requests

try:
    from colorama import Fore, Back, Style, init
    init(autoreset=True)
    HAS_COLOR = True
except:
    HAS_COLOR = False

    class Fore:
        RED = GREEN = YELLOW = CYAN = MAGENTA = WHITE = ""

    class Back:
        LIGHTBLACK_EX = ""

    class Style:
        BRIGHT = ""


class GödelProject:
    """Gestiona un proyecto de evolución de función individual"""

    def __init__(self, project_name: str, base_dir: str = "projects"):
        self.name = project_name
        self.base_dir = Path(base_dir)
        self.project_dir = self.base_dir / project_name
        self.history_dir = self.project_dir / "history"
        self.current_best = self.project_dir / "current_best.py"
        self.benchmark_file = self.project_dir / "benchmark.json"
        self.readme_file = self.project_dir / "README.md"

        self._ensure_dirs()
        self._load_benchmark()

    def _ensure_dirs(self):
        """Crea la estructura de directorios"""
        self.project_dir.mkdir(parents=True, exist_ok=True)
        self.history_dir.mkdir(exist_ok=True)

    def _load_benchmark(self):
        """Carga o crea el archivo de benchmark"""
        if self.benchmark_file.exists():
            with open(self.benchmark_file) as f:
                self.benchmark = json.load(f)
        else:
            self.benchmark = {
                "project": self.name,
                "created": time.strftime("%Y-%m-%d %H:%M:%S"),
                "baseline_time_ms": None,
                "best_time_ms": None,
                "total_improvement": "0%",
                "generations": [],
                "test_cases": []
            }

    def save_benchmark(self):
        """Persiste el benchmark actual"""
        with open(self.benchmark_file, 'w') as f:
            json.dump(self.benchmark, f, indent=2)

    def save_code(self, code: str, description: str, gen_num: int, is_best: bool = False):
        """Guarda versión de código en historial"""
        # Sanitizar nombre: reemplazar espacios y caracteres especiales
        safe_desc = description.replace(' ', '_').replace('/', '_').replace('\\', '_').replace(':', '_')
        filename = f"gen_{gen_num:02d}_{safe_desc}.py"
        filepath = self.history_dir / filename

        with open(filepath, 'w') as f:
            f.write(code)

        if is_best:
            # Crear symlink o copiar a current_best.py
            if self.current_best.exists():
                self.current_best.unlink()
            shutil.copy(filepath, self.current_best)

        return filepath

    def get_current_best_code(self) -> Optional[str]:
        """Obtiene el código de la mejor versión actual"""
        if self.current_best.exists():
            with open(self.current_best) as f:
                return f.read()
        return None

    def update_generation(self, gen_num: int, winner: str, time_ms: float, improvement_pct: float):
        """Actualiza información de una generación"""
        self.benchmark["generations"].append({
            "gen": gen_num,
            "winner": winner,
            "time_ms": round(time_ms * 1000, 4),
            "improvement": f"{improvement_pct:+.1f}%"
        })

        if self.benchmark["best_time_ms"] is None or time_ms < self.benchmark["best_time_ms"]:
            self.benchmark["best_time_ms"] = round(time_ms * 1000, 4)

        if self.benchmark["baseline_time_ms"] is not None:
            total_improvement = ((self.benchmark["baseline_time_ms"] - self.benchmark["best_time_ms"])
                               / self.benchmark["baseline_time_ms"]) * 100
            self.benchmark["total_improvement"] = f"{total_improvement:.1f}%"

        self.save_benchmark()

    def set_baseline(self, time_ms: float):
        """Establece el baseline inicial"""
        self.benchmark["baseline_time_ms"] = round(time_ms * 1000, 4)
        self.benchmark["best_time_ms"] = round(time_ms * 1000, 4)
        self.save_benchmark()

    def create_readme(self, func_name: str, description: str):
        """Crea README automático del proyecto"""
        readme = f"""# Proyecto: {self.name}

## Función: `{func_name}`

**Descripción:** {description}

## Estadísticas

- **Baseline:** {self.benchmark['baseline_time_ms']} ms
- **Mejor:** {self.benchmark['best_time_ms']} ms
- **Mejora Total:** {self.benchmark['total_improvement']}
- **Generaciones:** {len(self.benchmark['generations'])}

## Historial de Evolución

"""
        for gen in self.benchmark['generations']:
            readme += f"- Gen {gen['gen']}: **{gen['winner']}** ({gen['time_ms']} ms, {gen['improvement']})\n"

        with open(self.readme_file, 'w') as f:
            f.write(readme)


class GödelOptimizer:
    """Optimizador con soporte a Ollama"""

    def __init__(self, ollama_url: str = "http://localhost:11434", model: str = "mistral"):
        self.ollama_url = ollama_url
        self.model = model

    def check_ollama(self) -> bool:
        """Verifica que Ollama esté disponible"""
        try:
            requests.get(f"{self.ollama_url}/api/tags", timeout=5)
            return True
        except:
            return False

    def call_ollama(self, prompt: str, timeout: int = 180) -> str:
        """Llama a Ollama y obtiene respuesta"""
        try:
            response = requests.post(
                f"{self.ollama_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "temperature": 0.7
                },
                timeout=timeout
            )
            if response.status_code == 200:
                return response.json()["response"]
        except Exception as e:
            print(f"  ⚠️ Timeout de Ollama: {e}")
        return ""

    def create_function(self, description: str) -> Optional[Tuple[str, Callable, str]]:
        """
        Crea una función a partir de descripción natural

        Returns:
            (func_name, callable_func, source_code) o None
        """
        print(f"\n🔨 Creando función: {_colored(description[:50], Fore.CYAN)}...")
        print(_colored("   Esperando respuesta de Ollama (30-60 seg)...", Fore.YELLOW))

        prompt = f"""Crea una función Python basada en esta descripción:

"{description}"

REQUISITOS:
1. Código Python VÁLIDO y sintácticamente correcto
2. Nombre descriptivo (ej: calculate_primes, sum_digits, etc)
3. Completamente funcional
4. Simple pero funcional
5. Retorna SOLO código Python, sin explicaciones

Ejemplo:
```python
def nombre_funcion(param1, param2):
    \"\"\"Descripción\"\"\"
    resultado = ...
    return resultado
```

AHORA GENERA:"""

        result = self.call_ollama(prompt)

        if not result:
            return None

        # Extraer código
        code = self._extract_python_code(result)
        if not code:
            print(_colored("  ❌ No se pudo extraer código válido", Fore.RED))
            return None

        # Compilar y obtener función
        try:
            namespace = {}
            exec(code, namespace)
            func_name = self._find_function_name(code)

            if func_name and func_name in namespace:
                func = namespace[func_name]
                print(_colored(f"  ✓ Función creada: {func_name}()", Fore.GREEN))
                return func_name, func, code
        except Exception as e:
            print(_colored(f"  ❌ Error compilando: {e}", Fore.RED))

        return None

    def generate_improvements(self, func: Callable, code: str, num_improvements: int = 3) -> List[Tuple[str, str]]:
        """
        Genera mejoras del código existente

        Fuerza estrategias radicalmente diferentes
        """
        func_name = func.__name__

        prompt = f"""Analiza esta función y genera {num_improvements} mejoras RADICALMENTE DIFERENTES:

```python
{code}
```

INSTRUCCIONES CRÍTICAS:
1. Cada mejora DEBE usar estrategia COMPLETAMENTE DIFERENTE
2. OBLIGATORIAMENTE usa estas estrategias (una por mejora):
   - Mejora 1: Memoización/caching o estructura de datos más eficiente
   - Mejora 2: Fórmula matemática cerrada o algoritmo más eficiente (ej: Gauss, Binet)
   - Mejora 3: Uso intensivo de built-ins Python, set/dict, vectorización
3. Mantén nombre de función: {func_name}
4. TODAS deben ser código Python VÁLIDO
5. TODAS deben retornar el MISMO resultado
6. Retorna SOLO código sin explicaciones

Formato:
### Estrategia 1: [nombre]
```python
def {func_name}(...):
    ...
```

### Estrategia 2: [nombre]
```python
def {func_name}(...):
    ...
```

etc...

GENERA AHORA:"""

        result = self.call_ollama(prompt)
        improvements = self._parse_improvements(result, func_name)

        print(_colored(f"  ✓ Mejoras generadas: {len(improvements)}", Fore.GREEN))
        return improvements

    def _extract_python_code(self, text: str) -> Optional[str]:
        """Extrae código Python de la respuesta"""
        # Buscar bloque ```python...```
        lines = text.split('\n')
        in_code = False
        code_lines = []

        for line in lines:
            if '```python' in line or '```' in line:
                in_code = not in_code
                continue
            if in_code:
                code_lines.append(line)

        if code_lines:
            return '\n'.join(code_lines).strip()

        # Alternativa: buscar "def "
        for i, line in enumerate(lines):
            if line.strip().startswith('def '):
                return '\n'.join(lines[i:]).split('```')[0].strip()

        return None

    def _find_function_name(self, code: str) -> Optional[str]:
        """Encuentra el nombre de la función"""
        for line in code.split('\n'):
            if line.strip().startswith('def '):
                return line.split('def ')[1].split('(')[0].strip()
        return None

    def _parse_improvements(self, text: str, func_name: str) -> List[Tuple[str, str]]:
        """Extrae mejoras del texto de respuesta"""
        improvements = []
        lines = text.split('\n')
        i = 0

        while i < len(lines):
            line = lines[i]

            # Buscar headers (### Estrategia 1:, etc)
            if ('###' in line or 'Estrategia' in line) and ':' in line:
                name = line.split(':')[-1].strip().replace('#', '').strip()

                # Buscar código
                i += 1
                while i < len(lines) and '```python' not in lines[i] and '```' not in lines[i]:
                    i += 1

                if i < len(lines) and '```' in lines[i]:
                    i += 1
                    code_lines = []

                    while i < len(lines) and '```' not in lines[i]:
                        code_lines.append(lines[i])
                        i += 1

                    code = '\n'.join(code_lines).strip()

                    # Validar
                    if code and f"def {func_name}" in code:
                        try:
                            compile(code, '<string>', 'exec')
                            improvements.append((name, code))
                        except:
                            pass

            i += 1

        return improvements

    def benchmark(self, func: Callable, args: List, iterations: int = 5) -> float:
        """Mide tiempo de ejecución promedio"""
        times = []
        for _ in range(iterations):
            try:
                start = time.perf_counter()
                func(*args)
                end = time.perf_counter()
                times.append(end - start)
            except:
                return float('inf')

        return sum(times) / len(times) if times else float('inf')

    def infer_test_args(self, func: Callable) -> List:
        """Infiere argumentos de prueba de la firma de la función"""
        sig = inspect.signature(func)
        args = []

        for param_name, param in sig.parameters.items():
            if param_name in ('self', 'cls'):
                continue

            # Intenta inferir valor por defecto o tipo
            if param.default is not inspect.Parameter.empty:
                # Usa valor por defecto
                args.append(param.default)
            else:
                # Usa heurística: int=10, str="", list=[]
                if param.annotation == int or param.annotation == inspect.Parameter.empty:
                    args.append(10)
                elif param.annotation == str:
                    args.append("test")
                elif param.annotation == list:
                    args.append([1, 2, 3])
                elif param.annotation == float:
                    args.append(5.0)
                else:
                    args.append(10)

        # Si no hay argumentos, retornar lista vacía (función sin parámetros)
        return args


class GödelEvolutionEngine:
    """Motor de evolución infinita y persistente"""

    def __init__(self):
        self.optimizer = GödelOptimizer()

        if not self.optimizer.check_ollama():
            print(_colored("❌ Ollama no está corriendo", Fore.RED))
            print(_colored("   Ejecuta en otra terminal: ollama serve", Fore.YELLOW))
            exit(1)

    def create_new_project(self) -> Optional[GödelProject]:
        """Flujo para crear nueva función y proyecto"""
        print("\n" + "="*70)
        print(_colored("CREAR NUEVA FUNCIÓN", Fore.CYAN + Style.BRIGHT))
        print("="*70)

        description = input("\n📝 Describe la función: ").strip()
        if not description:
            print(_colored("❌ Descripción vacía", Fore.RED))
            return None

        # Crear función
        result = self.optimizer.create_function(description)
        if not result:
            print(_colored("❌ Error al crear función", Fore.RED))
            return None

        func_name, func, code = result

        # Crear proyecto
        project_name = input(f"\n📁 Nombre del proyecto [default: {func_name}_v1]: ").strip() or f"{func_name}_v1"

        project = GödelProject(project_name)

        # Guardar función inicial (CRÍTICO: is_best=True para crear current_best.py)
        project.save_code(code, "original", 0, is_best=True)
        project.create_readme(func_name, description)

        # Setup baseline - inferir argumentos automáticamente
        inferred_args = self.optimizer.infer_test_args(func)

        if inferred_args:
            test_val = input(f"   Valor de prueba para benchmark [default: {inferred_args[0]}]: ").strip()
            try:
                # Intenta reemplazar solo el primer argumento
                test_args = [int(test_val)] + inferred_args[1:]
            except:
                test_args = inferred_args
        else:
            # Función sin parámetros
            print("   ℹ️  Función sin parámetros (se ejecutará sin argumentos)")
            test_args = []

        print(f"\n⏱️  Midiendo rendimiento baseline...")
        baseline_time = self.optimizer.benchmark(func, test_args)
        project.set_baseline(baseline_time)
        project.benchmark["test_cases"] = test_args
        project.save_benchmark()

        print(f"\n{_colored('✓ Proyecto creado:', Fore.GREEN)} {_colored(project_name, Fore.GREEN + Style.BRIGHT)}")
        print(f"  {_colored('Baseline:', Fore.YELLOW)} {_colored(f'{baseline_time*1000:.4f} ms', Fore.CYAN)}")
        print(f"  {_colored('Ubicación:', Fore.YELLOW)} {_colored(str(project.project_dir), Fore.CYAN)}")

        return project

    def continue_project(self, project_name: str) -> Optional[GödelProject]:
        """Continúa optimizando un proyecto existente"""
        project = GödelProject(project_name)

        if not project.current_best.exists():
            print(_colored(f"❌ Proyecto {project_name} no tiene código válido", Fore.RED))
            return None

        print(f"\n{_colored('✓ Cargado proyecto:', Fore.GREEN)} {_colored(project_name, Fore.GREEN + Style.BRIGHT)}")
        best_time = project.benchmark.get('best_time_ms', 'inf')
        baseline_time = project.benchmark.get('baseline_time_ms', 'inf')

        # Mostrar tiempo solo si es válido
        if best_time != 'inf' and baseline_time != 'inf':
            print(f"  {_colored('Baseline:', Fore.YELLOW)} {_colored(f'{baseline_time} ms', Fore.CYAN)}")
            print(f"  {_colored('Mejor tiempo actual:', Fore.YELLOW)} {_colored(f'{best_time} ms', Fore.GREEN)}")
            print(f"  {_colored('Mejora total:', Fore.YELLOW)} {_colored(project.benchmark['total_improvement'], Fore.GREEN)}")
        else:
            print(_colored("  ℹ️  Proyecto aún sin benchmarking", Fore.YELLOW))

        return project

    def list_projects(self) -> List[str]:
        """Lista proyectos existentes"""
        projects_dir = Path("projects")
        if not projects_dir.exists():
            return []

        return [d.name for d in projects_dir.iterdir() if d.is_dir()]

    def evolve_project(self, project: GödelProject, max_generations: int = 3):
        """Ejecuta evolución infinita en un proyecto"""
        current_code = project.get_current_best_code()
        if not current_code:
            print(_colored("❌ No hay código para evolucionar", Fore.RED))
            return

        # Obtener función actual
        namespace = {}
        exec(current_code, namespace)
        func_name = list(namespace.keys())[-1]  # Última función definida
        current_func = namespace[func_name]

        # Obtener test_args del benchmark, pero verificar si son válidos
        test_args = project.benchmark.get("test_cases", [])

        # Validar que los test_args sean compatibles con la función
        sig = inspect.signature(current_func)
        num_params = len([p for p in sig.parameters.values() if p.name not in ('self', 'cls')])

        if num_params == 0 and test_args:
            # Función no toma argumentos pero tenemos test_args guardados
            print(_colored("ℹ️  Función sin parámetros (ignorando test_args previos)", Fore.YELLOW))
            test_args = []

        try:
            baseline_result = current_func(*test_args)
        except TypeError as e:
            print(_colored(f"❌ Error al ejecutar función: {e}", Fore.RED))
            # Intentar sin argumentos
            try:
                baseline_result = current_func()
                test_args = []
                print(_colored("✓ Usando función sin argumentos", Fore.YELLOW))
            except:
                print(_colored("❌ No se pudo ejecutar la función", Fore.RED))
                return

        current_time = self.optimizer.benchmark(current_func, test_args)

        print(f"\n{_colored('='*70, Fore.CYAN)}")
        print(_colored(f"EVOLUCIÓN: {project.name}", Fore.MAGENTA + Style.BRIGHT))
        print(f"{_colored('='*70, Fore.CYAN)}")
        print(f"Función: {_colored(f'{func_name}()', Fore.CYAN)}")
        print(f"Tiempo actual: {_colored(f'{current_time*1000:.4f} ms', Fore.YELLOW)}")

        for gen in range(1, max_generations + 1):
            print(f"\n{_colored(f'[GEN {gen}]', Fore.MAGENTA + Style.BRIGHT)} Generando mejoras...")
            print(_colored("-" * 70, Fore.CYAN))

            improvements = self.optimizer.generate_improvements(
                current_func,
                current_code,
                num_improvements=3
            )

            if not improvements:
                print(_colored("  ⚠️  No se generaron mejoras", Fore.YELLOW))
                continue

            gen_best = None
            gen_best_time = float('inf')

            for name, code in improvements:
                try:
                    namespace = {}
                    exec(code, namespace)
                    improved_func = namespace[func_name]

                    # Medir
                    improved_time = self.optimizer.benchmark(improved_func, test_args)

                    # Validar resultado
                    try:
                        improved_result = improved_func(*test_args)
                    except:
                        improved_result = None

                    if improved_result == baseline_result:
                        improvement_pct = ((current_time - improved_time) / current_time) * 100
                        if improved_time < current_time:
                            status = _colored("✓ MEJOR", Fore.GREEN)
                            time_color = Fore.GREEN
                        else:
                            status = _colored("✗", Fore.YELLOW)
                            time_color = Fore.YELLOW

                        print(f"  ├─ {name}: {_colored(f'{improved_time*1000:.4f} ms', time_color)} ({_colored(f'{improvement_pct:+.1f}%', Fore.CYAN)}) {status}")

                        if improved_time < gen_best_time:
                            gen_best_time = improved_time
                            gen_best = (name, code, improved_time)

                        if improved_time < current_time:
                            current_time = improved_time
                            current_code = code
                            current_func = improved_func

                    else:
                        print(f"  ├─ {name}: {_colored('✗ INCORRECTO', Fore.RED)}")

                except Exception as e:
                    print(f"  ├─ {name}: {_colored('✗ ERROR', Fore.RED)}")

            # Guardar mejor de la generación
            if gen_best:
                name, code, time_val = gen_best
                project.save_code(code, name, gen, is_best=True)
                improvement = ((project.benchmark["baseline_time_ms"] - time_val*1000)
                              / project.benchmark["baseline_time_ms"]) * 100
                project.update_generation(gen, name, time_val, improvement)

                # Mostrar código ganador
                print(f"\n  {_colored(f'[GEN {gen} GANADOR]', Fore.GREEN + Style.BRIGHT)} {_colored(name, Fore.GREEN)}: {_colored(f'{time_val*1000:.4f} ms', Fore.CYAN)}")
                print(f"\n  {_colored('📄 Código ganador:', Fore.YELLOW)}")
                print("  " + _colored("-" * 66, Fore.CYAN))
                for line in code.split('\n')[:10]:  # Mostrar primeras 10 líneas
                    print(f"  │ {_colored(line, Fore.WHITE)}")
                if len(code.split('\n')) > 10:
                    print(f"  │ {_colored(f'... ({len(code.split(chr(10))) - 10} líneas más)', Fore.CYAN)}")
                print("  " + _colored("-" * 66, Fore.CYAN))

        # Resumen final
        baseline_time = project.benchmark['baseline_time_ms']
        best_time = project.benchmark['best_time_ms']
        total_improvement = project.benchmark['total_improvement']
        num_generations = len(project.benchmark['generations'])

        print(f"\n{_colored('='*70, Fore.CYAN)}")
        print(_colored("RESUMEN FINAL", Fore.MAGENTA + Style.BRIGHT))
        print(f"{_colored('='*70, Fore.CYAN)}")
        print(f"{_colored('Baseline:', Fore.YELLOW)} {_colored(f'{baseline_time} ms', Fore.CYAN)}")
        print(f"{_colored('Mejor:', Fore.YELLOW)} {_colored(f'{best_time} ms', Fore.GREEN)}")
        print(f"{_colored('Mejora total:', Fore.YELLOW)} {_colored(total_improvement, Fore.GREEN + Style.BRIGHT)}")
        print(f"{_colored('Generaciones:', Fore.YELLOW)} {_colored(str(num_generations), Fore.CYAN)}")
        print(f"\n📁 {_colored('Ver detalles:', Fore.YELLOW)} {_colored(str(project.project_dir), Fore.CYAN)}")


def _colored(text: str, color: str = "") -> str:
    """Aplica color si está disponible"""
    if not HAS_COLOR:
        return text
    return f"{color}{text}{Style.RESET_ALL}"


def _print_header():
    """Imprime header ASCII mejorado"""
    header = f"""
{_colored('', Fore.CYAN)}{_colored('╔', Fore.CYAN)}{'═'*68}{_colored('╗', Fore.CYAN)}
{_colored('║', Fore.CYAN)}{' '*68}{_colored('║', Fore.CYAN)}
{_colored('║', Fore.CYAN)}{_colored('  🚀  GÖDEL v2: EVOLUCIÓN INFINITA DE CÓDIGO  🚀', Fore.MAGENTA + Style.BRIGHT).center(68)}{_colored('║', Fore.CYAN)}
{_colored('║', Fore.CYAN)}{' '*68}{_colored('║', Fore.CYAN)}
{_colored('║', Fore.CYAN)}{_colored('"Hazme una función" → Crea → Optimiza ∞ (persistente)'.center(68), Fore.YELLOW)}{_colored('║', Fore.CYAN)}
{_colored('║', Fore.CYAN)}{' '*68}{_colored('║', Fore.CYAN)}
{_colored('╚', Fore.CYAN)}{'═'*68}{_colored('╝', Fore.CYAN)}
"""
    print(header)


def main():
    """Interfaz principal"""
    _print_header()

    engine = GödelEvolutionEngine()

    while True:
        print("\n" + _colored("="*70, Fore.CYAN))

        # Listar proyectos existentes
        projects = engine.list_projects()
        if projects:
            print(_colored("PROYECTOS EXISTENTES:", Fore.MAGENTA + Style.BRIGHT))
            for i, p in enumerate(projects, 1):
                print(_colored(f"  {i}. {p}", Fore.CYAN))
            print()

        print(_colored("OPCIONES:", Fore.MAGENTA + Style.BRIGHT))
        print(_colored("  1. Crear nueva función", Fore.WHITE))
        print(_colored("  2. Continuar optimizando proyecto existente", Fore.WHITE))
        print(_colored("  3. Salir", Fore.WHITE))

        choice = input(f"\n{_colored('Elige opción (1-3):', Fore.YELLOW)} ").strip()

        if choice == "1":
            try:
                project = engine.create_new_project()
                if project:
                    max_gen = input(f"{_colored('¿Cuántas generaciones de evolución?', Fore.YELLOW)} [default: 3]: ").strip()
                    try:
                        max_gen = int(max_gen)
                    except:
                        max_gen = 3

                    engine.evolve_project(project, max_gen)
            except Exception as e:
                print(_colored(f"❌ Error: {e}", Fore.RED))

        elif choice == "2":
            projects = engine.list_projects()
            if not projects:
                print(_colored("❌ No hay proyectos aún", Fore.RED))
                continue

            print(f"\n{_colored('Proyectos disponibles:', Fore.MAGENTA + Style.BRIGHT)}")
            for i, p in enumerate(projects, 1):
                print(_colored(f"  {i}. {p}", Fore.CYAN))

            try:
                idx = int(input(f"{_colored('Elige proyecto (número):', Fore.YELLOW)} ")) - 1
                project_name = projects[idx]
            except:
                print(_colored("❌ Opción inválida", Fore.RED))
                continue

            project = engine.continue_project(project_name)
            if project:
                max_gen = input(f"{_colored('¿Cuántas generaciones?', Fore.YELLOW)} [default: 2]: ").strip()
                try:
                    max_gen = int(max_gen)
                except:
                    max_gen = 2

                engine.evolve_project(project, max_gen)

        elif choice == "3":
            print(f"\n{_colored('👋 ¡Hasta pronto!', Fore.GREEN + Style.BRIGHT)}")
            break

        else:
            print(_colored("❌ Opción no válida", Fore.RED))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n\n{_colored('⏹️  Programa interrumpido', Fore.YELLOW + Style.BRIGHT)}")
        print(_colored("Estado guardado automáticamente", Fore.GREEN))
    except Exception as e:
        print(f"\n{_colored(f'❌ Error: {e}', Fore.RED)}")
        import traceback
        traceback.print_exc()
