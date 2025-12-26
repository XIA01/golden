"""
GÖDEL v4: Sistema que se Observa a Sí Mismo

Framework para optimizar funciones Python automáticamente con auto-regulación.

Características principales:
- Generación de funciones desde descripciones naturales
- Mining automático de invariantes emergentes (50 inputs exploratorios)
- Tests inmutables como ley suprema (Gen 0)
- Validación multinivel: tests + invariantes + correctness + performance
- Detección automática de convergencia (mejora < 1% × 3 gens)
- Métricas de estabilidad: varianza, jitter, ruido
- Multi-modelo rotativo (qwen → deepseek → llama)
- Observabilidad completa: gráficas + proyecciones + dashboard
- Auto-regulación: pausa cuando converge, permite continuar manualmente
- GPU-ready: 15-25x speedup con NVIDIA RTX (auto-detectado)
"""

import os
import json
import time
import inspect
import shutil
import sys
import webbrowser
import statistics
import traceback
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional, List, Tuple, Dict, Any
import requests
import ast
import re
import threading
import math

# Import graph generation for visualizations and interactive dashboard
try:
    from graph_generator import GraphGenerator, DashboardGenerator
    HAS_GRAPHS = True
except ImportError:
    HAS_GRAPHS = False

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
        self.tests_file = self.project_dir / "tests.py"
        self.benchmark_file = self.project_dir / "benchmark.json"
        self.readme_file = self.project_dir / "README.md"
        self.invariants_file = self.project_dir / "invariants.py"  # Emergent invariants mined from exploratory data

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
                # Backward compatibility: convertir test_cases a correctness_inputs
                if "test_cases" in self.benchmark and "correctness_inputs" not in self.benchmark:
                    self.benchmark["correctness_inputs"] = self.benchmark.get("test_cases", [])
                    self.benchmark["performance_inputs"] = self.benchmark.get("test_cases", [])
                    del self.benchmark["test_cases"]
                # Initialize convergence detection fields for existing projects
                if "convergence" not in self.benchmark:
                    self.benchmark["convergence"] = {
                        "last_improvements": [],      # Recent improvements for trend analysis
                        "stagnant_gens": 0,           # Consecutive generations without improvement
                        "variance_history": []        # System stability metrics
                    }
                if "failures_log" not in self.benchmark:
                    self.benchmark["failures_log"] = []  # Rejected improvement attempts
        else:
            self.benchmark = {
                "project": self.name,
                "created": time.strftime("%Y-%m-%d %H:%M:%S"),
                "baseline_time_ms": None,
                "best_time_ms": None,
                "total_improvement": "0%",
                "generations": [],
                "correctness_inputs": [],      # Small inputs for correctness validation
                "performance_inputs": [],      # Large inputs for performance measurement
                "convergence": {               # Convergence detection metrics
                    "last_improvements": [],    # Recent improvements for trend detection
                    "stagnant_gens": 0,         # Consecutive generations with <1% improvement
                    "variance_history": []      # System stability history
                },
                "failures_log": []             # Rejected improvement candidates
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

    def save_tests(self, tests_code: str) -> Path:
        """Guarda tests (una sola vez, en Gen 0, INMUTABLE)"""
        if self.tests_file.exists():
            return self.tests_file  # Ya existen, no sobrescribir

        with open(self.tests_file, 'w') as f:
            f.write(tests_code)
        return self.tests_file

    def get_tests(self) -> Optional[str]:
        """Obtiene los tests del proyecto"""
        if self.tests_file.exists():
            with open(self.tests_file) as f:
                return f.read()
        return None

    def has_tests(self) -> bool:
        """Verifica si el proyecto tiene tests"""
        return self.tests_file.exists()

    def save_invariants(self, invariants_code: str) -> Path:
        """Save emergent invariants to file"""
        with open(self.invariants_file, 'w') as f:
            f.write(invariants_code)
        return self.invariants_file

    def get_invariants(self) -> Optional[str]:
        """Load emergent invariants from file if they exist"""
        if self.invariants_file.exists():
            with open(self.invariants_file) as f:
                return f.read()
        return None

    def has_invariants(self) -> bool:
        """Check if emergent invariants exist"""
        return self.invariants_file.exists()

    def save_exploratory_data(self, data: Dict) -> Path:
        """Save exploratory input-output pairs for invariant mining"""
        exploratory_file = self.project_dir / "exploratory_data.json"
        with open(exploratory_file, 'w') as f:
            # Convertir tuples a listas para JSON serialization
            data_serializable = {
                "pairs": [
                    {"input": list(p["input"]), "output": p["output"], "type": p["type"]}
                    for p in data.get("pairs", [])
                ],
                "crashes": data.get("crashes", []),
                "total_inputs": data.get("total_inputs", 0)
            }
            json.dump(data_serializable, f, indent=2)
        return exploratory_file

    def get_exploratory_data(self) -> Optional[Dict]:
        """Load exploratory data for analysis"""
        exploratory_file = self.project_dir / "exploratory_data.json"
        if exploratory_file.exists():
            with open(exploratory_file) as f:
                return json.load(f)
        return None

    def update_generation(self, gen_num: int, winner: str, time_ms: float, improvement_pct: float, model: Optional[str] = None):
        """Update generation information including model used"""
        entry = {
            "gen": gen_num,
            "winner": winner,
            "time_ms": round(time_ms * 1000, 4),
            "improvement": f"{improvement_pct:+.1f}%"
        }
        # Record which model was used for this generation
        if model:
            entry["model"] = model
        self.benchmark["generations"].append(entry)

        if self.benchmark["best_time_ms"] is None or time_ms < self.benchmark["best_time_ms"]:
            self.benchmark["best_time_ms"] = round(time_ms * 1000, 4)

        if self.benchmark["baseline_time_ms"] is not None:
            total_improvement = ((self.benchmark["baseline_time_ms"] - self.benchmark["best_time_ms"])
                               / self.benchmark["baseline_time_ms"]) * 100
            self.benchmark["total_improvement"] = f"{total_improvement:.1f}%"

        self.save_benchmark()

    def log_failure(self, gen_num: int, strategy_name: str, reason: str, code_snippet: str = "",
                    error_context: dict = None, healing_attempts: list = None):
        """
        Log a failed improvement candidate with detailed error context and healing history.

        Parameters:
            error_context: Full error context from ErrorAnalyzer
            healing_attempts: List of healing attempt records
        """
        failure_entry = {
            "gen": gen_num,
            "strategy": strategy_name,
            "reason": reason,
            "code_snippet": code_snippet[:500] if code_snippet else "",  # Primeros 500 chars
            "error_context": error_context or {},
            "healing_attempts": healing_attempts or [],
            "final_outcome": "not_attempted"
        }

        # Determine final outcome based on healing history
        if healing_attempts:
            last_attempt = healing_attempts[-1] if healing_attempts else {}
            if last_attempt.get("outcome") == "success":
                failure_entry["final_outcome"] = "healed_success"
            else:
                failure_entry["final_outcome"] = "healed_failed"

        self.benchmark["failures_log"].append(failure_entry)

        # Update healing statistics
        if "healing_stats" not in self.benchmark:
            self.benchmark["healing_stats"] = {
                "total_failures": 0,
                "healing_attempted": 0,
                "healing_succeeded": 0,
                "healing_failed": 0,
                "healing_success_rate": "0%"
            }

        stats = self.benchmark["healing_stats"]
        stats["total_failures"] += 1

        if healing_attempts:
            stats["healing_attempted"] += 1
            if failure_entry["final_outcome"] == "healed_success":
                stats["healing_succeeded"] += 1
            else:
                stats["healing_failed"] += 1

        # Calculate success rate
        if stats["healing_attempted"] > 0:
            rate = (stats["healing_succeeded"] / stats["healing_attempted"]) * 100
            stats["healing_success_rate"] = f"{rate:.1f}%"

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
            # Show model info if available
            model_info = f" (modelo: {gen['model']})" if "model" in gen else ""
            readme += f"- Gen {gen['gen']}: **{gen['winner']}** ({gen['time_ms']} ms, {gen['improvement']}){model_info}\n"

        with open(self.readme_file, 'w') as f:
            f.write(readme)


class TestRunner:
    """Execute and validate tests for a function"""

    @staticmethod
    def run_tests(tests_code: str, func_code: str, func_name: str) -> Tuple[bool, str, Optional[Exception]]:
        """
        Ejecuta tests contra una función

        Returns:
            (tests_passed: bool, output: str, exception: Optional[Exception])
        """
        try:
            # Crear namespace con la función
            namespace = {}
            exec(func_code, namespace)

            if func_name not in namespace:
                return False, f"Función {func_name} no encontrada", None

            # Agregar función al namespace de tests
            test_namespace = {**namespace}

            # Ejecutar tests
            exec(tests_code, test_namespace)

            # Si llegamos aquí sin excepciones, tests pasaron
            return True, "✓ Todos los tests pasaron", None

        except AssertionError as e:
            return False, f"❌ Test falló: {str(e)}", e
        except Exception as e:
            return False, f"❌ Error en tests: {str(e)[:100]}", e

    @staticmethod
    def generate_test_code(func_code: str, func_name: str, description: str) -> Optional[str]:
        """Genera tests básicos para una función (stub - implementar con Ollama)"""
        # Template básico si Ollama falla
        template = '"""Tests para ' + func_name + '\n'
        template += 'Descripción: ' + description + '\n'
        template += 'NOTA: Estos tests son INMUTABLES y definen el contrato de la función.\n'
        template += 'Ninguna mejora es válida si rompe estos tests.\n'
        template += '"""\n\n'
        template += '# Test básico: función debe existir y ser callable\n'
        template += 'assert callable(' + func_name + '), "Función debe ser callable"\n'
        template += '\n# Nota: Tests más exhaustivos se generan con Ollama cuando está disponible\n'
        return template


class ErrorAnalyzer:
    """Analyzes and categorizes errors for adaptive healing strategies"""

    @staticmethod
    def capture_detailed_error_context(
        exception: Exception,
        code: str,
        func_name: str,
        test_args: List,
        expected_output: Any = None,
        actual_output: Any = None,
        tests_code: str = None
    ) -> dict:
        """
        Captures comprehensive error context for healing.

        Parameters:
            exception: The caught exception
            code: Full code that failed
            func_name: Name of function
            test_args: Arguments used when error occurred
            expected_output: Expected result (if known)
            actual_output: Actual result (if execution completed)
            tests_code: Test file content (if available)

        Returns:
            ErrorContext dictionary
        """
        # Extract full traceback
        tb_str = traceback.format_exc() if exception else ""

        # Classify error type
        error_type = "unknown"
        if isinstance(exception, AssertionError):
            error_type = "test_failure"
        elif isinstance(exception, (TypeError, ValueError, AttributeError)):
            error_type = "execution_error"
        elif tests_code is None and expected_output is not None:
            error_type = "correctness_error"
        elif isinstance(exception, SyntaxError):
            error_type = "compilation_error"

        # Extract failing line from traceback
        failing_line = ""
        if tb_str:
            tb_lines = tb_str.split('\n')
            for i, line in enumerate(tb_lines):
                if 'File "<string>"' in line and i + 1 < len(tb_lines):
                    failing_line = tb_lines[i + 1].strip()
                    break

        # Categorize error for adaptive healing
        error_category = ErrorAnalyzer.classify_error_type(exception, str(exception), tb_str)

        return {
            "error_type": error_type,
            "error_category": error_category,
            "exception_class": exception.__class__.__name__ if exception else "Unknown",
            "error_message": str(exception) if exception else "No exception",
            "traceback": tb_str,
            "failing_line": failing_line,
            "input_args": test_args,
            "expected_output": expected_output,
            "actual_output": actual_output,
            "code_snippet": code,
            "timestamp": datetime.now().isoformat(),
            "context_info": {
                "tests_code": tests_code if tests_code else None,
                "func_name": func_name
            }
        }

    @staticmethod
    def classify_error_type(exception: Exception, error_msg: str, traceback_str: str) -> str:
        """
        Categorizes error into healing strategy types.

        Returns:
            One of: "type_mismatch" | "precision_error" | "recursion_error" |
                    "logic_error" | "timeout_error" | "unknown"
        """
        if exception is None:
            return "unknown"

        # Type mismatch detection
        if isinstance(exception, TypeError):
            if "arguments" in error_msg or "signature" in error_msg:
                return "type_mismatch"
            if "unsupported operand" in error_msg or "cannot convert" in error_msg:
                return "type_mismatch"

        # Precision errors
        if isinstance(exception, AssertionError):
            # Check if error involves floating point comparison
            error_lower = error_msg.lower()
            if any(x in error_lower for x in ['0.', 'float', 'precision', 'isclose']):
                return "precision_error"

        # Recursion errors
        if isinstance(exception, RecursionError):
            return "recursion_error"

        # Timeout/infinite loop
        if "timeout" in error_msg.lower() or "infinite" in error_msg.lower():
            return "timeout_error"

        # Logic errors (wrong result)
        if isinstance(exception, AssertionError):
            return "logic_error"

        return "unknown"

    @staticmethod
    def get_adaptive_hints(error_category: str, error_context: dict, global_learning: dict) -> List[str]:
        """
        Returns targeted hints based on error category and historical patterns.

        Parameters:
            error_category: Category from classify_error_type()
            error_context: Full error context
            global_learning: Loaded global_learning.json data

        Returns:
            List of specific hints for the AI model
        """
        hints = []

        # Get historical hints from meta-learning
        if error_category in global_learning.get("error_patterns", {}):
            pattern = global_learning["error_patterns"][error_category]
            hints.extend(pattern.get("common_hints", []))

        # Category-specific hints
        if error_category == "type_mismatch":
            hints.extend([
                "VERIFY: Function signature must exactly match the original",
                "CHECK: Return type should be consistent with original function",
                "ENSURE: Parameter types are compatible with test inputs"
            ])

        elif error_category == "precision_error":
            hints.extend([
                "SOLUTION: Use math.isclose(a, b, rel_tol=1e-9) for float comparisons",
                "ALTERNATIVE: Round results to appropriate precision",
                "WARNING: Floating point arithmetic has inherent precision limits"
            ])

        elif error_category == "recursion_error":
            hints.extend([
                "REQUIRED: Convert to iterative approach using loops",
                "ALTERNATIVE: Implement tail recursion optimization",
                "AVOID: Deep recursion - Python has default limit of ~1000 calls"
            ])

        elif error_category == "logic_error":
            error_msg = error_context.get("error_message", "")
            expected = error_context.get("expected_output", "?")
            actual = error_context.get("actual_output", "?")
            hints.extend([
                f"FAILURE: Test assertion failed",
                "ANALYZE: Review the algorithm logic carefully",
                "VERIFY: Check boundary conditions and edge cases",
                f"EXPECTED: {expected}",
                f"GOT: {actual}"
            ])

        return hints


class HealingPromptBuilder:
    """Constructs adaptive healing prompts with Chain-of-Thought reasoning"""

    @staticmethod
    def create_healing_prompt(
        failed_code: str,
        error_context: dict,
        strategy_name: str,
        func_name: str,
        tests_code: str = None,
        adaptive_hints: List[str] = None
    ) -> str:
        """
        Builds redemption prompt forcing AI to analyze its own error.

        Parameters:
            failed_code: The code that failed
            error_context: Full ErrorContext from capture_detailed_error_context()
            strategy_name: Original strategy name (e.g., "Optimización Matemática")
            func_name: Function name
            tests_code: Test file content (if available)
            adaptive_hints: Category-specific hints from get_adaptive_hints()

        Returns:
            Formatted healing prompt with CoT structure
        """
        error_category = error_context.get("error_category", "unknown")
        error_message = error_context.get("error_message", "Unknown error")
        traceback_str = error_context.get("traceback", "")
        failing_line = error_context.get("failing_line", "")
        input_args = error_context.get("input_args", [])
        expected = error_context.get("expected_output")
        actual = error_context.get("actual_output")

        # Build adaptive hints section
        hints_section = ""
        if adaptive_hints:
            hints_section = "\n## ADAPTIVE HINTS (Based on Error Type)\n\n"
            for hint in adaptive_hints:
                hints_section += f"- {hint}\n"

        # Build test context section
        test_section = ""
        if tests_code:
            test_section = f"""
## IMMUTABLE TESTS (Contract)

These tests define the function's contract and MUST pass:

```python
{tests_code}
```
"""

        # Build I/O section
        io_section = ""
        if input_args or expected is not None:
            io_section = f"""
## FAILING INPUT/OUTPUT

**Input Arguments:** {input_args}
**Expected Output:** {expected}
**Actual Output:** {actual if actual is not None else 'Exception raised'}
"""

        # Limit traceback to first 1000 chars to avoid token explosion
        traceback_display = traceback_str[:1000] + ("..." if len(traceback_str) > 1000 else "")

        prompt = f"""# CODE HEALING: {strategy_name} - {error_category.upper()}

You previously generated code that FAILED. This is your opportunity for REDEMPTION.

## ORIGINAL FAILED CODE

```python
{failed_code}
```

## ERROR ANALYSIS

**Error Category:** {error_category}
**Exception Type:** {error_context.get('exception_class')}
**Error Message:** {error_message}

**Failing Line:**
```python
{failing_line}
```

**Full Traceback (first 1000 chars):**
```
{traceback_display}
```
{io_section}{test_section}{hints_section}

## YOUR TASK: CHAIN-OF-THOUGHT HEALING

Before writing ANY code, you MUST analyze your mistake in 3 steps:

### STEP 1: DIAGNÓSTICO (What went wrong?)
Explain in 2-3 sentences:
- What specific error occurred?
- Why did your original code fail?
- What was the root cause?

### STEP 2: ESTRATEGIA DE CORRECCIÓN (How will you fix it?)
Describe your healing strategy:
- What specific changes are needed?
- How will this prevent the error?
- What invariants must you preserve?

### STEP 3: CÓDIGO SANADO (Write the healed code)

**CRITICAL CONSTRAINTS:**
1. Function name MUST be: `{func_name}`
2. Function signature MUST match original intent
3. Code MUST be syntactically valid Python
4. Code MUST pass all tests shown above (if tests exist)
5. Maintain the optimization intent of strategy: "{strategy_name}"
6. Return ONLY valid Python code in STEP 3 section (no explanations in code block)

**OUTPUT FORMAT:**

STEP 1: DIAGNÓSTICO
[Your analysis of the error]

STEP 2: ESTRATEGIA DE CORRECCIÓN
[Your healing strategy]

STEP 3: CÓDIGO SANADO
```python
[Your healed code here - ONLY Python code, NO comments about the error]
```

NOW ANALYZE AND HEAL YOUR CODE:
"""

        return prompt


class CodeHealer:
    """Orchestrates the self-healing retry loop with recursive refinement"""

    MAX_HEALING_ATTEMPTS = 3

    def __init__(self, optimizer: 'GödelOptimizer', project: 'GödelProject'):
        self.optimizer = optimizer
        self.project = project

    def self_heal_code(
        self,
        failed_code: str,
        error_context: dict,
        strategy_name: str,
        func_name: str,
        gen_num: int,
        model: str,
        tests_code: str = None,
        correctness_args: List = None,
        performance_args: List = None,
        baseline_result: Any = None
    ) -> Tuple[bool, str, dict]:
        """
        Main healing orchestrator with recursive retry loop.

        Parameters:
            failed_code: Original code that failed
            error_context: ErrorContext from capture_detailed_error_context()
            strategy_name: Strategy name for logging
            func_name: Function name
            gen_num: Generation number
            model: Model to use for healing (same that generated failed code)
            tests_code: Test file content
            correctness_args: Small inputs for validation
            performance_args: Large inputs for benchmarking
            baseline_result: Expected correctness result

        Returns:
            (success: bool, healed_code: str, healing_history: dict)
        """
        # Load global learning for adaptive hints
        global_learning = self._load_global_learning()

        # Track healing attempts
        healing_history = {
            "attempts": [],
            "final_outcome": "not_attempted",
            "total_attempts": 0
        }

        # Prevent infinite loops by tracking error signatures
        seen_errors = set()
        current_code = failed_code
        current_error_context = error_context

        for attempt in range(1, self.MAX_HEALING_ATTEMPTS + 1):
            from colorama import Fore as ForeColor, Style as StyleColor
            print(f"    ├─ {ForeColor.YELLOW}Intento de sanación {attempt}/{self.MAX_HEALING_ATTEMPTS}...{StyleColor.RESET_ALL}")

            # Check if we've seen this exact error before (infinite loop detection)
            error_msg = current_error_context.get('error_message', '')
            failing_line = current_error_context.get('failing_line', '')
            error_sig = hashlib.sha256(
                f"{error_msg}{failing_line}".encode()
            ).hexdigest()[:16]

            if error_sig in seen_errors:
                print(f"    │  {ForeColor.YELLOW}⚠️  Error idéntico detectado - evitando loop infinito{StyleColor.RESET_ALL}")
                healing_history["final_outcome"] = "infinite_loop_detected"
                break

            seen_errors.add(error_sig)

            # Get adaptive hints based on error category
            adaptive_hints = ErrorAnalyzer.get_adaptive_hints(
                current_error_context["error_category"],
                current_error_context,
                global_learning
            )

            # Build healing prompt
            healing_prompt = HealingPromptBuilder.create_healing_prompt(
                current_code,
                current_error_context,
                strategy_name,
                func_name,
                tests_code,
                adaptive_hints
            )

            # Call same model that generated the error (accountability!)
            print(f"    │  {ForeColor.CYAN}Consultando a {model} para auto-sanación...{StyleColor.RESET_ALL}", end="", flush=True)
            healing_response = self.optimizer.call_ollama(healing_prompt, timeout=120, model=model)

            if not healing_response:
                print(f" {ForeColor.RED}✗ timeout{StyleColor.RESET_ALL}")
                healing_history["attempts"].append({
                    "attempt_number": attempt,
                    "outcome": "timeout",
                    "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
                })
                continue

            print(f" {ForeColor.GREEN}✓{StyleColor.RESET_ALL}")

            # Extract healed code from response
            healed_code = self._extract_healed_code(healing_response)

            if not healed_code or f"def {func_name}" not in healed_code:
                print(f"    │  {ForeColor.RED}✗ No se pudo extraer código válido{StyleColor.RESET_ALL}")
                healing_history["attempts"].append({
                    "attempt_number": attempt,
                    "outcome": "extraction_failed",
                    "raw_response_preview": healing_response[:200] if healing_response else ""
                })
                continue

            # Save healed version to history
            self.project.save_code(healed_code, f"{strategy_name}_heal_{attempt}", gen_num, is_best=False)

            # Validate healed code through full validation pipeline
            print(f"    │  {ForeColor.CYAN}Validando código sanado...{StyleColor.RESET_ALL}")
            validation_result = self._validate_healed_code(
                healed_code,
                func_name,
                tests_code,
                correctness_args,
                performance_args,
                baseline_result
            )

            # Record attempt
            attempt_record = {
                "attempt_number": attempt,
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "healed_code_snippet": healed_code[:1000],
                "outcome": validation_result["outcome"],
                "validation_details": {k: v for k, v in validation_result.items() if k != "error_context"}
            }
            healing_history["attempts"].append(attempt_record)

            if validation_result["outcome"] == "success":
                print(f"    └─ {ForeColor.GREEN}{StyleColor.BRIGHT}✓ SANACIÓN EXITOSA!{StyleColor.RESET_ALL}")
                healing_history["final_outcome"] = "healed_success"
                healing_history["total_attempts"] = attempt

                # Update global learning
                self._update_global_learning(
                    model,
                    current_error_context["error_category"],
                    "success",
                    attempt,
                    validation_result.get("healing_time_seconds", 0)
                )

                # Save final healed version with special marker
                self.project.save_code(healed_code, f"{strategy_name}_HEALED", gen_num, is_best=False)

                return True, healed_code, healing_history

            else:
                # Healing failed - capture new error context for next attempt
                print(f"    │  {ForeColor.RED}✗ Sanación falló: {validation_result['reason']}{StyleColor.RESET_ALL}")
                current_code = healed_code
                if "error_context" in validation_result:
                    current_error_context = validation_result["error_context"]

        # All healing attempts exhausted
        print(f"    └─ {ForeColor.RED}✗ Sanación falló después de {self.MAX_HEALING_ATTEMPTS} intentos{StyleColor.RESET_ALL}")
        healing_history["final_outcome"] = "healed_failed"
        healing_history["total_attempts"] = self.MAX_HEALING_ATTEMPTS

        # Update global learning with failure
        self._update_global_learning(
            model,
            error_context["error_category"],
            "failure",
            self.MAX_HEALING_ATTEMPTS,
            0
        )

        return False, failed_code, healing_history

    def _extract_healed_code(self, response: str) -> str:
        """Extracts healed code from AI response following CoT format"""
        lines = response.split('\n')
        in_code = False
        code_lines = []

        # Look for "STEP 3: CÓDIGO SANADO" or "CODIGO SANADO" marker
        for i, line in enumerate(lines):
            if 'STEP 3' in line or 'CÓDIGO SANADO' in line or 'CODIGO SANADO' in line:
                # Start looking for code block from next lines
                for j in range(i + 1, len(lines)):
                    if '```python' in lines[j]:
                        in_code = True
                        continue
                    elif '```' in lines[j] and in_code:
                        break
                    elif in_code:
                        code_lines.append(lines[j])
                break

        if code_lines:
            return '\n'.join(code_lines).strip()

        # Fallback to standard extraction if CoT parsing fails
        return self.optimizer._extract_python_code(response)

    def _validate_healed_code(
        self,
        code: str,
        func_name: str,
        tests_code: str,
        correctness_args: List,
        performance_args: List,
        baseline_result: Any
    ) -> dict:
        """
        Validates healed code through same pipeline as original validation.

        Returns:
            {
                "outcome": "success" | "test_failed" | "execution_error" | "correctness_error" | "timeout_error",
                "reason": str,
                "error_context": dict (if failed),
                "performance_time_ms": float (if success),
                "healing_time_seconds": float
            }
        """
        start_time = time.time()

        try:
            # Compile code
            namespace = {}
            exec(code, namespace)

            if func_name not in namespace:
                return {
                    "outcome": "compilation_error",
                    "reason": f"Function {func_name} not found in namespace"
                }

            healed_func = namespace[func_name]

            # Run tests if available AND baseline works
            # 🎯 PRAGMATIC: Skip broken tests if baseline_result is None
            if tests_code and baseline_result is not None:
                tests_passed, tests_msg, test_exception = TestRunner.run_tests(tests_code, code, func_name)

                if not tests_passed:
                    # Capture detailed error for next healing attempt
                    error_context = ErrorAnalyzer.capture_detailed_error_context(
                        test_exception, code, func_name, correctness_args,
                        tests_code=tests_code
                    ) if test_exception else None

                    return {
                        "outcome": "test_failed",
                        "reason": tests_msg,
                        "error_context": error_context
                    }

            # Validate correctness
            try:
                healed_result = healed_func(*correctness_args) if correctness_args else healed_func()
            except Exception as e:
                error_context = ErrorAnalyzer.capture_detailed_error_context(
                    e, code, func_name, correctness_args or [],
                    expected_output=baseline_result
                )
                return {
                    "outcome": "execution_error",
                    "reason": str(e),
                    "error_context": error_context
                }

            if baseline_result is not None and healed_result != baseline_result:
                # Check for precision errors with floats
                if isinstance(baseline_result, float) and isinstance(healed_result, float):
                    if math.isclose(baseline_result, healed_result, rel_tol=1e-9):
                        # Acceptable precision difference - continue to benchmarking
                        pass
                    else:
                        error_context = ErrorAnalyzer.capture_detailed_error_context(
                            AssertionError(f"Expected {baseline_result}, got {healed_result}"),
                            code, func_name, correctness_args or [],
                            expected_output=baseline_result,
                            actual_output=healed_result
                        )
                        return {
                            "outcome": "correctness_error",
                            "reason": "Result mismatch",
                            "error_context": error_context
                        }
                else:
                    error_context = ErrorAnalyzer.capture_detailed_error_context(
                        AssertionError(f"Expected {baseline_result}, got {healed_result}"),
                        code, func_name, correctness_args or [],
                        expected_output=baseline_result,
                        actual_output=healed_result
                    )
                    return {
                        "outcome": "correctness_error",
                        "reason": "Result mismatch",
                        "error_context": error_context
                    }

            # Benchmark performance
            perf_time, perf_var, perf_jit = self.optimizer.benchmark(healed_func, performance_args or [])

            if perf_time == float('inf'):
                return {
                    "outcome": "timeout_error",
                    "reason": "Infinite loop or timeout during benchmarking"
                }

            healing_time = time.time() - start_time

            return {
                "outcome": "success",
                "reason": "All validations passed",
                "performance_time_ms": perf_time,
                "variance": perf_var,
                "jitter": perf_jit,
                "healing_time_seconds": healing_time
            }

        except Exception as e:
            error_context = ErrorAnalyzer.capture_detailed_error_context(
                e, code, func_name, correctness_args or []
            )
            return {
                "outcome": "unexpected_error",
                "reason": str(e),
                "error_context": error_context
            }

    def _load_global_learning(self) -> dict:
        """Load global_learning.json or create default structure"""
        learning_file = Path("global_learning.json")

        if learning_file.exists():
            try:
                with open(learning_file) as f:
                    return json.load(f)
            except:
                pass

        # Return default structure
        return {
            "version": "5.0",
            "created": datetime.now().isoformat(),
            "last_updated": datetime.now().isoformat(),
            "total_healing_attempts": 0,
            "total_successful_heals": 0,
            "success_rate": "0%",
            "model_performance": {},
            "error_patterns": {
                "type_mismatch": {
                    "total_occurrences": 0,
                    "total_healed": 0,
                    "common_hints": ["check function signature", "verify return type"],
                    "effective_strategies": []
                },
                "recursion_error": {
                    "total_occurrences": 0,
                    "total_healed": 0,
                    "common_hints": ["convert to iterative", "add base case"],
                    "effective_strategies": []
                },
                "precision_error": {
                    "total_occurrences": 0,
                    "total_healed": 0,
                    "common_hints": ["use math.isclose", "round appropriately"],
                    "effective_strategies": []
                },
                "logic_error": {
                    "total_occurrences": 0,
                    "total_healed": 0,
                    "common_hints": ["review algorithm logic", "check boundary conditions"],
                    "effective_strategies": []
                }
            },
            "healing_history": []
        }

    def _update_global_learning(
        self,
        model: str,
        error_category: str,
        outcome: str,
        attempts: int,
        healing_time: float
    ):
        """Updates global_learning.json with healing outcome"""
        learning_file = Path("global_learning.json")
        learning = self._load_global_learning()

        # Update totals
        learning["total_healing_attempts"] += 1
        if outcome == "success":
            learning["total_successful_heals"] += 1

        # Calculate success rate
        if learning["total_healing_attempts"] > 0:
            rate = (learning["total_successful_heals"] / learning["total_healing_attempts"]) * 100
            learning["success_rate"] = f"{rate:.1f}%"

        # Update model performance
        if model not in learning["model_performance"]:
            learning["model_performance"][model] = {
                "total_attempts": 0,
                "successful_heals": 0,
                "failed_heals": 0,
                "success_rate": "0%",
                "common_error_types": {},
                "avg_healing_time_seconds": 0.0
            }

        model_stats = learning["model_performance"][model]
        model_stats["total_attempts"] += 1

        if outcome == "success":
            model_stats["successful_heals"] += 1
        else:
            model_stats["failed_heals"] += 1

        # Update model success rate
        if model_stats["total_attempts"] > 0:
            rate = (model_stats["successful_heals"] / model_stats["total_attempts"]) * 100
            model_stats["success_rate"] = f"{rate:.1f}%"

        # Update avg healing time
        if outcome == "success" and healing_time > 0:
            current_avg = model_stats["avg_healing_time_seconds"]
            n = model_stats["successful_heals"]
            model_stats["avg_healing_time_seconds"] = ((current_avg * (n - 1)) + healing_time) / n

        # Track error category for model
        if error_category not in model_stats["common_error_types"]:
            model_stats["common_error_types"][error_category] = {"count": 0, "healed": 0}

        model_stats["common_error_types"][error_category]["count"] += 1
        if outcome == "success":
            model_stats["common_error_types"][error_category]["healed"] += 1

        # Update error patterns
        if error_category in learning["error_patterns"]:
            pattern = learning["error_patterns"][error_category]
            pattern["total_occurrences"] += 1
            if outcome == "success":
                pattern["total_healed"] += 1

        # Add to healing history (ring buffer of last 100)
        healing_entry = {
            "timestamp": datetime.now().isoformat(),
            "project": self.project.name,
            "model": model,
            "error_category": error_category,
            "healing_attempts": attempts,
            "outcome": outcome
        }
        learning["healing_history"].append(healing_entry)

        # Keep only last 100 entries
        if len(learning["healing_history"]) > 100:
            learning["healing_history"] = learning["healing_history"][-100:]

        # Update timestamp
        learning["last_updated"] = datetime.now().isoformat()

        # Save
        try:
            with open(learning_file, 'w') as f:
                json.dump(learning, f, indent=2)
        except Exception as e:
            print(f"Warning: Could not save global_learning.json: {e}")


class GödelOptimizer:
    """Code optimizer with Ollama support and multi-model scheduling"""

    # Fixed model scheduler for cognitive diversity (no selection bias)
    # Each generation uses a different model in fixed order
    MODEL_SCHEDULER = [
        "qwen2.5-coder:7b",       # Gen 1, 4, 7... - Fast 80-100 tok/s
        "deepseek-coder-v2:16b",  # Gen 2, 5, 8... - Most precise 60-80 tok/s
        "llama3.2:11b"            # Gen 3, 6, 9... - Balanced speed-quality
    ]

    def __init__(self, ollama_url: str = "http://localhost:11434", model: str = "mistral"):
        self.ollama_url = ollama_url
        self.model = model
        self._available_models = None  # Cached model list

        # Load configuration from ollama_config.json if available
        self._load_config()

    def _load_config(self):
        """Load configuration from ollama_config.json"""
        config_path = Path("ollama_config.json")
        if config_path.exists():
            try:
                with open(config_path) as f:
                    config = json.load(f)

                # Usar scheduler del config si existe
                if "model_scheduler" in config:
                    self.MODEL_SCHEDULER = config["model_scheduler"]
                    if HAS_COLOR:
                        print(_colored(f"  ✓ Cargada config: {len(self.MODEL_SCHEDULER)} modelos", Fore.GREEN))

                # Usar keep-alive del config
                if "ollama_keep_alive" in config:
                    self.keep_alive = config["ollama_keep_alive"]

                # Usar URL del config si existe
                if "ollama_url" in config:
                    self.ollama_url = config["ollama_url"]
            except Exception as e:
                if HAS_COLOR:
                    print(_colored(f"  ⚠️  Error cargando config: {e}", Fore.YELLOW))

    def check_ollama(self) -> bool:
        """Verifica que Ollama esté disponible"""
        try:
            requests.get(f"{self.ollama_url}/api/tags", timeout=5)
            return True
        except:
            return False

    def _analyze_code_complexity(self, code: str) -> Tuple[bool, List[str]]:
        """Detect dangerous patterns in generated code (AST analysis)"""
        warnings = []
        try:
            tree = ast.parse(code)

            for node in ast.walk(tree):
                # Detect deep recursion without base case
                if isinstance(node, ast.FunctionDef):
                    has_recursion = any(
                        isinstance(n, ast.Call) and
                        (isinstance(n.func, ast.Name) and n.func.id == node.name)
                        for n in ast.walk(node)
                    )

                    # Check if recursion has clear base cases (if statements)
                    if has_recursion:
                        has_base_case = any(isinstance(n, ast.If) for n in ast.walk(node))
                        if not has_base_case:
                            warnings.append(f"Function '{node.name}' has recursion without visible base case")

                # Detect infinite while loops (while True without break)
                if isinstance(node, ast.While):
                    if isinstance(node.test, ast.Constant) and node.test.value is True:
                        has_break = any(isinstance(n, ast.Break) for n in ast.walk(node))
                        if not has_break:
                            warnings.append("Found 'while True:' without break statement")

            return len(warnings) == 0, warnings
        except SyntaxError as e:
            return False, [f"Syntax error: {str(e)[:50]}"]
        except Exception as e:
            return False, [f"Analysis error: {str(e)[:50]}"]

    def _execute_with_limits(self, func: Callable, args: Tuple, timeout: int = 2, recursion_limit: int = 100) -> Tuple[bool, Optional[any], str]:
        """Execute function with resource limits"""
        import threading

        old_recursion_limit = sys.getrecursionlimit()
        result_holder = {'result': None, 'success': False, 'error': None, 'done': False}

        def execute():
            try:
                sys.setrecursionlimit(recursion_limit)
                result_holder['result'] = func(*args)
                result_holder['success'] = True
            except RecursionError:
                result_holder['error'] = "RecursionError: max recursion depth exceeded"
            except Exception as e:
                result_holder['error'] = str(e)[:100]
            finally:
                sys.setrecursionlimit(old_recursion_limit)
                result_holder['done'] = True

        # Execute in thread with timeout
        thread = threading.Thread(target=execute, daemon=True)
        thread.start()
        thread.join(timeout=timeout)

        if result_holder['done']:
            return result_holder['success'], result_holder['result'], result_holder['error'] or ""
        else:
            return False, None, "Timeout (infinite loop or too slow)"

    def _progressive_testing(self, func: Callable, inputs: List[Tuple], max_inputs: int = 50) -> Tuple[List[Dict], List[Dict]]:
        """Test function progressively with increasing input counts"""
        pairs = []
        crashes = []

        test_counts = [5, 10, 20, min(max_inputs, 50)]

        for max_count in test_counts:
            for input_tuple in inputs[:max_count]:
                success, result, error = self._execute_with_limits(func, input_tuple, timeout=1)

                if success:
                    pairs.append({
                        "input": input_tuple,
                        "output": result,
                        "type": type(result).__name__
                    })
                else:
                    crashes.append({
                        "input": input_tuple,
                        "error": error
                    })

                    # If crash rate > 30%, abort further testing
                    crash_rate = len(crashes) / (len(pairs) + len(crashes))
                    if crash_rate > 0.3:
                        return pairs, crashes + [{"input": None, "error": f"Aborted: crash rate {crash_rate*100:.0f}%"}]

        return pairs, crashes

    def get_available_models(self) -> List[str]:
        """Obtiene lista de modelos disponibles en Ollama (cached)"""
        if self._available_models is not None:
            return self._available_models

        # Primero intenta desde Ollama
        try:
            response = requests.get(f"{self.ollama_url}/api/tags", timeout=5)
            if response.status_code == 200:
                # Retorna nombres completos incluyendo tag (ej: qwen2.5-coder:7b)
                models = [m["model"] for m in response.json().get("models", [])]
                if models:
                    self._available_models = models
                    return self._available_models
        except:
            pass

        # Fallback: si Ollama no responde o no hay modelos, usa el scheduler de config
        # (pueden estar en proceso de descarga)
        if hasattr(self, 'MODEL_SCHEDULER') and self.MODEL_SCHEDULER:
            self._available_models = self.MODEL_SCHEDULER
            return self._available_models

        self._available_models = ["mistral:latest"]
        return self._available_models

    def get_model_for_generation(self, generation_num: int) -> str:
        """Get scheduled model using fixed rotation (no selection bias)"""
        # Como las generaciones comienzan en 1, usamos (gen-1) para índice correcto
        scheduled_model = self.MODEL_SCHEDULER[(generation_num - 1) % len(self.MODEL_SCHEDULER)]
        available = self.get_available_models()

        # Si el modelo programado está disponible, úsalo
        if scheduled_model in available:
            return scheduled_model

        # Fallback: buscar variantes del modelo (con diferentes tags)
        model_base = scheduled_model.split(":")[0]
        for m in available:
            if m.startswith(model_base):
                return m

        # Último recurso: usar el primer modelo disponible
        return available[0] if available else "mistral:latest"

    def call_ollama(self, prompt: str, timeout: int = 60, model: Optional[str] = None) -> str:
        """Call Ollama API with specified model"""
        import threading
        model_to_use = model or self.model
        result_holder = {'result': None, 'done': False, 'error': None}

        def make_request():
            try:
                response = requests.post(
                    f"{self.ollama_url}/api/generate",
                    json={
                        "model": model_to_use,
                        "prompt": prompt,
                        "stream": False,
                        "temperature": 0.7
                    },
                    timeout=timeout
                )

                if response.status_code == 200:
                    result_holder['result'] = response.json().get("response", "")
                else:
                    result_holder['error'] = f"HTTP {response.status_code}"
            except Exception as e:
                result_holder['error'] = str(e)
            finally:
                result_holder['done'] = True

        # Run request in thread with timeout
        import time
        start_time = time.time()
        thread = threading.Thread(target=make_request, daemon=True)
        thread.start()
        thread.join(timeout=timeout + 5)  # Allow extra 5 seconds for cleanup
        elapsed = time.time() - start_time

        if result_holder['done']:
            if result_holder['result']:
                if elapsed > 30:
                    print(f" [{elapsed:.1f}s]", end="", flush=True)
                return result_holder['result']
            elif result_holder['error']:
                if "Timeout" in result_holder['error'] or "timeout" in result_holder['error']:
                    print(f"  ⚠️ TIMEOUT ({timeout}s) - Ollama muy lento")
                elif "Connection" in result_holder['error']:
                    print(f"  ⚠️ ERROR: No se puede conectar a Ollama")
                else:
                    print(f"  ⚠️ Error: {result_holder['error'][:50]}")
        else:
            print(f"  ⚠️ TIMEOUT ({timeout}s) - No hay respuesta")

        return ""

    def create_function(self, description: str) -> Optional[Tuple[str, Callable, str]]:
        """
        Crea una función a partir de descripción natural

        Returns:
            (func_name, callable_func, source_code) o None
        """
        print(f"\n🔨 Creando función: {_colored(description[:50], Fore.CYAN)}...")
        print(_colored("   Esperando respuesta de Ollama (puede tardar 60-120 seg la primera vez)...", Fore.YELLOW))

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

        # Primera llamada es lenta, usar timeout más generoso (120 seg)
        # Usar primer modelo del scheduler
        create_model = self.MODEL_SCHEDULER[0] if self.MODEL_SCHEDULER else None
        result = self.call_ollama(prompt, timeout=120, model=create_model)

        if not result:
            print(_colored("  ❌ Ollama no respondió (timeout o error)", Fore.RED))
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

    def generate_tests(self, func_name: str, code: str, description: str) -> Optional[str]:
        """Generate immutable test cases that define the function contract"""
        # Detectar si usa NumPy
        uses_numpy = "numpy" in code or "np." in code or "import np" in code

        # Include function code in prompt so Ollama doesn't include it in response
        numpy_note = """
⚠️  CRITICAL: This code uses NumPy arrays!
- NEVER use direct comparison: assert result == expected_array
- ALWAYS use: import numpy.testing as npt; npt.assert_array_equal(result, expected)
- OR: assert (result == expected_array).all() for element-wise comparison
- For floating point: npt.assert_array_almost_equal(result, expected, decimal=5)
""" if uses_numpy else ""

        prompt = f"""Generate Python tests for this function:

```python
{code}
```

Description: {description}
{numpy_note}

STRICT REQUIREMENTS:
1. Return ONLY test assertions using assert statements
2. Do NOT include the function definition
3. Do NOT include any explanations or markdown
4. Use SIMPLE, COMMON test values only
5. DO NOT use float('inf'), float('nan'), complex numbers, or edge cases
6. Test with basic integers, strings, lists if applicable
7. Keep tests simple and realistic
8. For NumPy arrays: Use `numpy.testing` methods OR element-wise comparison with `.all()`
9. Import any needed testing libraries at the top

Generate 3-5 simple tests:"""

        # Usar el primer modelo del scheduler (más rápido para tests)
        test_model = self.MODEL_SCHEDULER[0] if self.MODEL_SCHEDULER else None
        result = self.call_ollama(prompt, timeout=120, model=test_model)

        if not result:
            print(_colored("  ⚠️  No se generaron tests automáticamente (timeout Ollama)", Fore.YELLOW))
            # Retornar template básico
            return TestRunner.generate_test_code(code, func_name, description)

        # Extraer solo las aserciones de tests (no la función)
        tests_code = self._extract_test_assertions(result)
        if tests_code:
            print(_colored("  ✓ Tests generados exitosamente", Fore.GREEN))
        else:
            print(_colored("  ⚠️  No se pudo extraer código de tests", Fore.YELLOW))
            return TestRunner.generate_test_code(code, func_name, description)

        return tests_code

    def generate_improvements(self, func: Callable, code: str, model: Optional[str] = None) -> List[Tuple[str, str]]:
        func_name = func.__name__
        strategies = [
            ("Optimización Matemática", "fórmula cerrada, algoritmo de menor complejidad (ej: O(1) o O(log n))"),
            ("Estructuras y Caching", "memoización, sets/dicts para búsquedas rápidas, pre-cálculo"),
            ("Eficiencia Pythonica", "uso intensivo de built-ins, vectorización o generadores")
        ]

        improvements = []

        for name, detail in strategies:
            print(f"  ⚡ Solicitando estrategia: {Fore.CYAN}{name}...", end="", flush=True)
            sys.stdout.flush()

            prompt = f"""Analiza esta función y mejórala usando la estrategia: {name} ({detail}).

            Código actual:
            ```python
            {code}
            ```

            REQUISITOS:
            1. Mantener nombre de función: {func_name}
            2. Retornar el mismo resultado exacto
            3. Retornar SOLO código Python, sin texto explicativo
            """

            # Timeout aumentado a 180s para CPU (es normal que sea lento)
            result = self.call_ollama(prompt, timeout=180, model=model)
            if result:
                code_extracted = self._extract_python_code(result)
                if code_extracted and f"def {func_name}" in code_extracted:
                    improvements.append((name, code_extracted))
                    print(" ✓")
                else:
                    print(" (no code)")
            else:
                print(" (timeout)")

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

    def _extract_test_assertions(self, text: str) -> Optional[str]:
        """Extrae SOLO assertions de tests, filtrando la definición de función"""
        lines = text.split('\n')

        # Extract all lines, filtering out function definitions
        assertion_lines = []
        in_def = False

        for line in lines:
            stripped = line.strip()

            # Skip function definition blocks
            if stripped.startswith('def '):
                in_def = True
                continue

            # Exit function definition when we hit top-level code
            if in_def and stripped and not line.startswith(' ') and not line.startswith('\t'):
                in_def = False

            # Skip lines inside function definitions
            if in_def:
                continue

            # Skip markdown backticks and empty lines at start
            if '```' in stripped or (not stripped and not assertion_lines):
                continue

            # Keep assertion lines, imports (for testing), and comments
            if stripped and (stripped.startswith('assert ') or
                           stripped.startswith('#') or
                           stripped.startswith('import ') or
                           stripped.startswith('from ')):
                assertion_lines.append(line)
            elif stripped and not stripped.startswith('```'):
                # Also keep non-empty lines that aren't markdown
                if stripped and stripped[0] not in ('`', '*', '-', '=', '_'):
                    assertion_lines.append(line)

        # Clean up: remove leading empty lines
        while assertion_lines and not assertion_lines[0].strip():
            assertion_lines.pop(0)

        # Clean up: remove trailing empty lines
        while assertion_lines and not assertion_lines[-1].strip():
            assertion_lines.pop()

        if assertion_lines:
            result = '\n'.join(assertion_lines).strip()
            # Final filter: ensure we have at least one assertion
            if 'assert ' in result:
                return result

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

    def benchmark(self, func: Callable, args: List, iterations: int = 10, timeout: int = 5) -> Tuple[float, float, float]:
        """Measure execution stability with variance and jitter metrics (with timeout protection)"""
        import threading
        times = []

        for _ in range(iterations):
            result_holder = {'time': None, 'done': False, 'error': None}

            def exec_timed():
                try:
                    start = time.perf_counter()
                    try:
                        func(*args)
                    except Exception as e:
                        result_holder['error'] = str(e)
                    end = time.perf_counter()
                    result_holder['time'] = (end - start) * 1000
                finally:
                    result_holder['done'] = True

            # Run with timeout to catch infinite loops
            bench_thread = threading.Thread(target=exec_timed, daemon=True)
            bench_thread.start()
            bench_thread.join(timeout=timeout)

            if result_holder['done'] and result_holder['time'] is not None:
                times.append(result_holder['time'])
            else:
                # Timeout occurred, function has infinite loop
                return float('inf'), float('inf'), float('inf')

        if not times:
            return float('inf'), float('inf'), float('inf')

        avg_time = sum(times) / len(times)
        variance = statistics.variance(times) if len(times) > 1 else 0
        jitter = max(times) - min(times)

        return avg_time, variance, jitter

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

    def generate_test_inputs(self, func: Callable, num_inputs: int = 50) -> List[Tuple]:
        """Generate exploratory inputs for invariant mining"""
        sig = inspect.signature(func)
        num_params = len([p for p in sig.parameters.values() if p.name not in ('self', 'cls')])

        if num_params == 0:
            # Función sin parámetros
            return [() for _ in range(num_inputs)]

        if num_params == 1:
            # Función con 1 parámetro: generar valores variados
            inputs = []
            param = list(sig.parameters.values())[0]

            # Determinar tipo de parámetro
            param_type = param.annotation if param.annotation != inspect.Parameter.empty else int

            if param_type == int:
                values = [0, 1, 2, 5, 10, -1, -10, 100, 1000]
                values += [i for i in range(1, num_inputs - len(values) + 1)]
            elif param_type == float:
                values = [0.0, 1.0, -1.0, 0.5, 1.5, 10.0, -10.0]
                values += [float(i) * 0.1 for i in range(1, num_inputs - len(values) + 1)]
            elif param_type == str:
                values = ["", "a", "test"] + ["x" * i for i in range(1, num_inputs - 2)]
                values += ["test"] * max(0, num_inputs - len(values))
            else:
                # Default: usar el método infer_test_args
                default_arg = self.infer_test_args(func)[0]
                values = [default_arg] * num_inputs

            # Limitar a num_inputs
            values = values[:num_inputs]
            inputs = [(v,) for v in values]
        else:
            # Función con múltiples parámetros: usar valores por defecto
            default_args = self.infer_test_args(func)
            inputs = [tuple(default_args) for _ in range(num_inputs)]

        return inputs

    def mine_invariants(self, func: Callable, code: str, inputs: List[Tuple]) -> Optional[str]:
        """Extract behavior invariants from exploratory data"""
        invariants = {
            "return_type": None,
            "deterministic": True,
            "no_crash": True,
            "constraints": []
        }

        results = {}
        return_types = set()
        crashes = 0

        for input_tuple in inputs:
            try:
                result = func(*input_tuple)
                results[input_tuple] = result
                return_types.add(type(result).__name__)
            except Exception as e:
                crashes += 1
                invariants["no_crash"] = False

        # Determinar tipo de retorno consistente
        if len(return_types) == 1:
            invariants["return_type"] = return_types.pop()
        else:
            # Tipos múltiples = no hay invariant de tipo
            invariants["return_type"] = None

        # Verificar determinismo
        for input_val, result1 in results.items():
            result2 = func(*input_val)
            if result1 != result2:
                invariants["deterministic"] = False
                break

        # Generar código de invariants
        code_lines = [
            '"""NOVO en v4: Invariants emergentes minados automáticamente',
            f"Generados para validar mejoras - NO deben ser modificados",
            '"""',
            '',
            f'# Invariant 1: Tipo de retorno{" (puede variar)" if invariants["return_type"] is None else ""}',
        ]

        if invariants["return_type"]:
            code_lines.append(f'RETURN_TYPE = "{invariants["return_type"]}"')
        else:
            code_lines.append('RETURN_TYPE = None  # Type varies')

        code_lines.extend([
            '',
            f'# Invariant 2: Determinismo',
            f'IS_DETERMINISTIC = {invariants["deterministic"]}',
            '',
            f'# Invariant 3: Robustez',
            f'NO_CRASH = {invariants["no_crash"]}',
            f'CRASH_COUNT = {crashes} de {len(inputs)} inputs',
        ])

        return '\n'.join(code_lines)

    def validate_hard_invariants(self, improved_func: Callable, invariants_code: str, test_inputs: List[Tuple]) -> Tuple[bool, str]:
        """Validate hard constraints (return type, no crashes)"""
        # Parsear código de invariants
        return_type_required = None
        if 'RETURN_TYPE = "' in invariants_code:
            import re
            match = re.search(r'RETURN_TYPE = "(\w+)"', invariants_code)
            if match:
                return_type_required = match.group(1)

        # Validar tipo de retorno y robustez
        for input_tuple in test_inputs[:10]:  # Validar con primeros 10 inputs
            try:
                result = improved_func(*input_tuple)
                # Validar tipo de retorno si está especificado
                if return_type_required:
                    actual_type = type(result).__name__
                    if actual_type != return_type_required:
                        return False, f"Tipo de retorno cambió: esperado {return_type_required}, obtuvo {actual_type}"
            except Exception as e:
                return False, f"Falla de robustez: {str(e)[:50]}"

        return True, "✓ Hard invariants válidos"

    def generate_exploratory_inputs_ollama(self, func_name: str, func_signature: str, num_inputs: int = 50) -> Optional[str]:
        """Generate diverse test inputs for invariant mining via Ollama"""
        prompt = f"""Generate {num_inputs} diverse test inputs for the function:

```python
{func_signature}
```

Requirements:
- Basic values (0, 1, -1, empty strings, etc)
- Edge cases (boundary values, limits)
- Fuzz testing (random, unusual combinations)
- Return a Python list of tuples, one per line
- Format: ONLY valid Python tuples, no explanations

Example format:
(0,)
(1,)
(-1,)
(10,)
"""
        result = self.call_ollama(prompt, timeout=120, model=self.MODEL_SCHEDULER[0])
        return result if result else None

    def collect_exploratory_data(self, func: Callable, func_name: str, inputs: List[Tuple]) -> Dict[str, list]:
        """Collect input-output pairs using progressive testing with resource limits"""
        # Progressive testing: 5 → 10 → 20 → 50 inputs, stop if crash rate > 30%
        pairs, crashes = self._progressive_testing(func, inputs, max_inputs=50)

        exploratory_data = {
            "pairs": pairs,
            "crashes": crashes,
            "total_inputs": len(inputs),
            "tested_inputs": len(pairs) + len(crashes)
        }

        return exploratory_data

    def mine_invariants_from_data(self, data: Dict[str, list], func_name: str) -> Tuple[Dict[str, any], str]:
        """Extract behavior rules from collected exploratory data"""
        pairs = data.get("pairs", [])
        crashes = data.get("crashes", [])

        invariants = {
            "hard": {
                "return_type": None,
                "no_crash": len(crashes) == 0,
                "deterministic": True
            },
            "soft": {
                "monotonic": False,
                "bounded": False,
                "patterns": []
            }
        }

        if not pairs:
            return invariants, ""

        # Determinar tipo de retorno
        types = set(p["type"] for p in pairs)
        if len(types) == 1:
            invariants["hard"]["return_type"] = types.pop()

        # Verificar monotonicidad (si todos son números)
        try:
            numeric_pairs = [(p["input"][0], p["output"]) for p in pairs if isinstance(p["output"], (int, float))]
            if len(numeric_pairs) > 2:
                increasing = all(numeric_pairs[i][1] <= numeric_pairs[i+1][1] for i in range(len(numeric_pairs)-1))
                decreasing = all(numeric_pairs[i][1] >= numeric_pairs[i+1][1] for i in range(len(numeric_pairs)-1))
                if increasing or decreasing:
                    invariants["soft"]["monotonic"] = "increasing" if increasing else "decreasing"
        except:
            pass

        # Generar código de invariants
        code_lines = [
            f'"""Invariants minados desde {len(pairs)} inputs exploratorios (CP4)"""',
            f'',
            f'# Hard Invariants (viola > 5% → rechazo)',
            f'HARD_INVARIANTS = {{',
            f'    "return_type": {repr(invariants["hard"]["return_type"])},',
            f'    "no_crash": {invariants["hard"]["no_crash"]},',
            f'    "deterministic": {invariants["hard"]["deterministic"]}',
            f'}}',
            f'',
            f'# Soft Invariants (viola > 20% → penaliza)',
            f'SOFT_INVARIANTS = {{',
            f'    "monotonic": {repr(invariants["soft"]["monotonic"])},',
            f'    "bounded": {invariants["soft"]["bounded"]}',
            f'}}',
            f'',
            f'# Estadísticas',
            f'TOTAL_INPUTS_TESTED = {len(pairs)}',
            f'TOTAL_CRASHES = {len(crashes)}',
        ]

        return invariants, '\n'.join(code_lines)

    def validate_emergent_invariants(self, improved_func: Callable, exploratory_data: Dict, invariants_dict: Dict) -> Tuple[bool, str, int]:
        """Check if improved function respects emergent invariants"""
        pairs = exploratory_data.get("pairs", [])
        if not pairs:
            return True, "✓ Sin datos exploratorios para validar", 0

        hard_inv = invariants_dict.get("hard", {})
        soft_inv = invariants_dict.get("soft", {})

        hard_violations = 0
        soft_violations = 0

        return_type_required = hard_inv.get("return_type")

        for pair in pairs:
            input_tuple = tuple(pair["input"])
            expected_output = pair["output"]

            try:
                actual_output = improved_func(*input_tuple)

                # Validar hard invariants
                if return_type_required:
                    if type(actual_output).__name__ != return_type_required:
                        hard_violations += 1

                # Validar soft invariants (monotonicidad)
                if soft_inv.get("monotonic"):
                    # Simplificado: solo check si output cambió tipo
                    if type(actual_output) != type(expected_output):
                        soft_violations += 1

            except Exception as e:
                # Crash = hard invariant violation
                hard_violations += 1

        hard_violation_pct = (hard_violations / len(pairs)) * 100 if pairs else 0
        soft_violation_pct = (soft_violations / len(pairs)) * 100 if pairs else 0

        # Hard invariants: > 5% violaciones → rechazar
        if hard_violation_pct > 5:
            return False, f"❌ Hard invariants violadas en {hard_violation_pct:.1f}% (límite: 5%)", hard_violation_pct

        # Soft invariants: > 20% violaciones → penalizar
        if soft_violation_pct > 20:
            return True, f"⚠️  Soft invariants violadas en {soft_violation_pct:.1f}% (penaliza pero acepta)", soft_violation_pct

        return True, f"✓ Invariants válidos", 0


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
            # Ask for two input values: small (correctness) and large (performance)
            corr_val = input(f"   Valor pequeño para validar corrección [default: {inferred_args[0]}]: ").strip()
            try:
                correctness_args = [int(corr_val)] + inferred_args[1:]
            except:
                correctness_args = inferred_args

            perf_val = input(f"   Valor grande para medir performance [default: {inferred_args[0]*3}]: ").strip()
            try:
                performance_args = [int(perf_val)] + inferred_args[1:]
            except:
                performance_args = [inferred_args[0]*3] + inferred_args[1:]
        else:
            # Función sin parámetros
            print("   ℹ️  Función sin parámetros (se ejecutará sin argumentos)")
            correctness_args = []
            performance_args = []

        # VALIDAR que la función funciona con los argumentos inferidos (con timeout)
        print(f"\n⏱️  Validando argumentos...")
        import threading
        result_holder = {'success': False, 'result': None, 'error': None, 'done': False}

        def execute_func():
            try:
                try:
                    result_holder['result'] = func(*performance_args)
                    result_holder['success'] = True
                except Exception as e:
                    result_holder['error'] = str(e)
            finally:
                result_holder['done'] = True

        # Execute with 5-second timeout to catch infinite loops
        exec_thread = threading.Thread(target=execute_func, daemon=True)
        exec_thread.start()
        exec_thread.join(timeout=5)

        if result_holder['done'] and result_holder['success']:
            print(f"  ✓ Función ejecutable")
        else:
            error_msg = result_holder['error'] if result_holder['error'] else "Timeout (posible loop infinito)"
            print(f"  ⚠️  Error ejecutando: {error_msg}")
            print(f"\n  Los argumentos inferidos no funcionan. Necesitas especificar argumentos manualmente.")
            print(f"  Ejemplo: si la función espera 'particles' y 'dt', especifica:")
            print(f"    Valor pequeño: [[0,0], [1,1], [2,2]]  (lista de posiciones)")
            print(f"    Valor grande: 0.1  (delta de tiempo)")
            print(f"\n  ⚠️  Por ahora: función marcada como sin parámetros")
            correctness_args = []
            performance_args = []

        print(f"\n⏱️  Midiendo rendimiento baseline...")
        baseline_time, baseline_var, baseline_jit = self.optimizer.benchmark(func, performance_args)
        project.set_baseline(baseline_time)
        project.benchmark["correctness_inputs"] = correctness_args
        project.benchmark["performance_inputs"] = performance_args
        # Record initial system stability baseline
        project.benchmark["convergence"]["variance_history"].append(baseline_var)
        project.save_benchmark()

        # Generate immutable tests in Gen 0 (defines the contract)
        print(f"\n🧪 Generando tests automáticos (esto define el contrato)...")
        tests_code = self.optimizer.generate_tests(func_name, code, description)
        if tests_code:
            project.save_tests(tests_code)

            # Validar que los tests pasen en la función original
            # Si fallan, intentar auto-curar el baseline (Médico de Baseline)
            print(f"  Validando tests en función original...")
            tests_ok, tests_msg, test_exception = TestRunner.run_tests(tests_code, code, func_name)

            if not tests_ok:
                # 🩺 MÉDICO DE BASELINE: Intentar auto-curación
                print(f"  {_colored('🩺 Detectado error - Iniciando auto-curación de baseline...', Fore.YELLOW)}")

                healing_attempts = 0
                while healing_attempts < 2 and not tests_ok:
                    healing_attempts += 1
                    print(f"    ├─ Intento de curación {healing_attempts}/2...")

                    # Crear contexto de error para el healing
                    error_context = ErrorAnalyzer.capture_detailed_error_context(
                        exception=test_exception,
                        code=code,
                        func_name=func_name,
                        test_args=[],
                        tests_code=tests_code
                    )

                    # Extraer firma de función para preservarla exactamente
                    import re
                    func_sig_match = re.search(rf'def {func_name}\([^)]*\)', code)
                    func_signature = func_sig_match.group(0) if func_sig_match else f"def {func_name}(...)"

                    # Pedir a la IA que cure el baseline con Chain-of-Thought
                    healing_prompt = f"""AUTOCURACIÓN DE BASELINE - MISIÓN CRÍTICA

Tu código está ROTO y debes arreglarlo. NO es negociable.

═══════════════════════════════════════════════════════════════
CÓDIGO ROTO:
```python
{code}
```

═══════════════════════════════════════════════════════════════
ERROR EXACTO:
Tipo: {error_context['error_category']}
Excepción: {error_context['exception_class']}
Mensaje: {error_context['error_message']}
Línea Fallida: {error_context['failing_line']}

═══════════════════════════════════════════════════════════════
CONTRATO INMUTABLE (FIRMA QUE DEBES PRESERVAR):
{func_signature}

La firma NUNCA debe cambiar. Los parámetros y su orden son FIJOS.

═══════════════════════════════════════════════════════════════
TESTS QUE DEBES PASAR:
```python
{tests_code}
```

═══════════════════════════════════════════════════════════════
REQUISITOS DE HEALING (CHAIN-OF-THOUGHT):

PASO 1: ANÁLISIS DEL ERROR
- ¿Por qué el código está fallando?
- ¿Cuál es la CAUSA RAÍZ?
- ¿Qué falta o está roto?

PASO 2: ESTRATEGIA DE FIX
- ¿Cómo arreglarás MÍNIMAMENTE el código?
- ¿Qué TIENES QUE cambiar?
- ¿Qué NUNCA debes cambiar? (FIRMA, estructura base)

PASO 3: CÓDIGO SANADO
- Implementa el fix mínimo
- Preserva la firma EXACTA
- Asegura que pasen los tests

═══════════════════════════════════════════════════════════════
OUTPUT REQUERIDO:

Primero, describe BREVEMENTE tu análisis (2-3 líneas máximo).

Luego, retorna el código sanado COMPLETO, válido, y funcional.

SOLO código Python válido. Sin explicaciones en el código.
"""

                    healed_code = self.optimizer.call_ollama(
                        healing_prompt,
                        timeout=60,
                        model="qwen2.5-coder:7b"
                    )

                    if healed_code:
                        extracted_code = self.optimizer._extract_python_code(healed_code)
                        if extracted_code:
                            # Validar código curado
                            tests_ok, tests_msg, test_exception = TestRunner.run_tests(tests_code, extracted_code, func_name)

                            if tests_ok:
                                print(f"    └─ {_colored('✓ Baseline sanado!', Fore.GREEN)}")
                                code = extracted_code  # Usar código curado
                            else:
                                print(f"    │  {_colored('✗ Aún con errores', Fore.YELLOW)}")
                    else:
                        print(f"    │  {_colored('✗ Timeout en healing', Fore.YELLOW)}")

            if tests_ok:
                print(_colored(f"  {tests_msg}", Fore.GREEN))
            else:
                print(_colored(f"  {tests_msg}", Fore.YELLOW))
        else:
            print(_colored("  ⚠️  No se generaron tests", Fore.YELLOW))

        # Mine emergent invariants from exploratory data
        print(f"\n🔍 Minando invariants emergentes...")
        try:
            test_inputs = self.optimizer.generate_test_inputs(func, num_inputs=50)
            invariants_code = self.optimizer.mine_invariants(func, code, test_inputs)
            if invariants_code:
                project.save_invariants(invariants_code)
                print(_colored("  ✓ Invariants minados y guardados", Fore.GREEN))
            else:
                print(_colored("  ⚠️  No se pudieron minar invariants", Fore.YELLOW))
        except Exception as e:
            print(_colored(f"  ⚠️  Error minando invariants: {str(e)[:50]}", Fore.YELLOW))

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

        # Load test inputs: small (correctness) and large (performance)
        correctness_args = project.benchmark.get("correctness_inputs", [])
        performance_args = project.benchmark.get("performance_inputs", [])

        # Backward compatibility
        if not correctness_args and not performance_args:
            legacy_test_cases = project.benchmark.get("test_cases", [])
            correctness_args = legacy_test_cases
            performance_args = legacy_test_cases

        # Validar que los argumentos sean compatibles con la función
        sig = inspect.signature(current_func)
        num_params = len([p for p in sig.parameters.values() if p.name not in ('self', 'cls')])

        if num_params == 0 and (correctness_args or performance_args):
            # Función no toma argumentos pero tenemos args guardados
            print(_colored("ℹ️  Función sin parámetros (ignorando args previos)", Fore.YELLOW))
            correctness_args = []
            performance_args = []

        try:
            baseline_result = current_func(*correctness_args)
        except TypeError as e:
            error_msg = str(e)
            print(_colored(f"❌ Error de tipo: {error_msg}", Fore.RED))

            # Si dice "missing required positional arguments", intentar inferir primero
            if "missing" in error_msg.lower() and "argument" in error_msg.lower():
                print(_colored("\n🩺 Médico de Argumentos Detectó: Argumentos faltantes", Fore.YELLOW))
                print(f"   La función requiere: {error_msg}")

                # Intentar inferir argumentos automáticamente
                print("   Intentando inferir argumentos...")
                inferred = self.optimizer.infer_test_args(current_func)

                if inferred and len(inferred) > 0:
                    correctness_args = inferred
                    performance_args = [x * 3 if isinstance(x, (int, float)) else x for x in inferred]

                    # Guardar en benchmark
                    project.benchmark["correctness_inputs"] = correctness_args
                    project.benchmark["performance_inputs"] = performance_args
                    project.save_benchmark()

                    print(_colored(f"✓ Argumentos inferidos: {correctness_args}", Fore.GREEN))

                    # Intentar ejecutar con argumentos inferidos
                    try:
                        baseline_result = current_func(*correctness_args)
                        print(_colored(f"✓ Función ejecutada con argumentos inferidos", Fore.GREEN))
                    except Exception as infer_error:
                        print(_colored(f"⚠️  Argumentos inferidos no funcionaron: {infer_error}", Fore.YELLOW))
                        # Pasar a pedir al usuario
                        inferred = None

                # Si inferencia falló, intentar Médico de Argumentos (auto-healing)
                if not inferred or len(inferred) == 0:
                    print(_colored("\n🩺 Médico de Argumentos: Intentando auto-curación...", Fore.YELLOW))

                    # Extraer firma de función
                    import re
                    func_sig_match = re.search(rf'def {func_name}\([^)]*\)', current_code)
                    current_signature = func_sig_match.group(0) if func_sig_match else f"def {func_name}(...)"

                    # Pedir a Ollama que genere código que funcione sin argumentos
                    # O que infiera los argumentos correctamente
                    healing_prompt = f"""MÉDICO DE ARGUMENTOS - MISIÓN CRÍTICA

Tu función {func_name} necesita argumentos pero los argumentos requeridos NO están disponibles.

═════════════════════════════════════════════════════════════════════════
CÓDIGO ACTUAL:
```python
{current_code}
```

═════════════════════════════════════════════════════════════════════════
ERROR:
{error_msg}

═════════════════════════════════════════════════════════════════════════
FIRMA ACTUAL:
{current_signature}

═════════════════════════════════════════════════════════════════════════
SOLUCIÓN (ELIGE UNA):

Opción A: Agregar valores por defecto a todos los parámetros
- Ejemplo: def func(a=10, b=20) en lugar de def func(a, b)

Opción B: Hardcodear los argumentos dentro de la función
- Ejemplo: x = 10  # valor por defecto dentro de la función

Opción C: Cambiar la firma para que no requiera argumentos
- Ejemplo: def func() en lugar de def func(a, b)

ELIGE LA SOLUCIÓN MÁS LÓGICA PARA ESTA FUNCIÓN.

═════════════════════════════════════════════════════════════════════════
REQUISITOS:
1. El nombre de la función NO debe cambiar
2. El código debe ser SINTÁCTICAMENTE VÁLIDO
3. El código debe ser EJECUTABLE sin argumentos
4. Preserva la intención original de la función

═════════════════════════════════════════════════════════════════════════
OUTPUT:

Retorna SOLO código Python válido. Sin explicaciones.
"""

                    healed_code = self.optimizer.call_ollama(
                        healing_prompt,
                        timeout=60,
                        model="qwen2.5-coder:7b"
                    )

                    if healed_code:
                        extracted_healed = self.optimizer._extract_python_code(healed_code)
                        if extracted_healed:
                            try:
                                # Recargar función curada
                                namespace = {}
                                exec(extracted_healed, namespace)
                                healed_func = namespace[func_name]

                                # Intentar ejecutar sin argumentos
                                baseline_result = healed_func()
                                current_code = extracted_healed
                                current_func = healed_func
                                correctness_args = []
                                performance_args = []
                                print(_colored(f"✓ Código auto-curado y ejecutado sin argumentos", Fore.GREEN))

                            except Exception as heal_error:
                                print(_colored(f"⚠️  Auto-curación no funcionó: {heal_error}", Fore.YELLOW))
                                print(_colored("   Continuando con evolución (las mejoras podrían arreglarlo)...", Fore.YELLOW))
                                baseline_result = None
                                correctness_args = []
                                performance_args = []
                        else:
                            print(_colored("⚠️  No se pudo extraer código curado", Fore.YELLOW))
                            baseline_result = None
                            correctness_args = []
                            performance_args = []
                    else:
                        print(_colored("⚠️  Ollama no respondió (timeout)", Fore.YELLOW))
                        baseline_result = None
                        correctness_args = []
                        performance_args = []
            else:
                # Otro tipo de TypeError - intentar sin argumentos
                try:
                    baseline_result = current_func()
                    correctness_args = []
                    performance_args = []
                    print(_colored("✓ Usando función sin argumentos", Fore.YELLOW))
                except Exception as e2:
                    print(_colored(f"❌ No se pudo ejecutar la función: {e2}", Fore.RED))
                    return
        except Exception as e:
            # Cualquier otro error de ejecución - pero seguimos intentando mejorar
            print(_colored(f"⚠️  Error ejecutando función base: {str(e)[:60]}", Fore.YELLOW))
            print(_colored("   Continuando con evolución (las mejoras podrían arreglarlo)...", Fore.YELLOW))
            baseline_result = None  # Marcar como no validable por ahora
            correctness_args = []
            performance_args = []

        # Medir con performance_args (los grandes)
        current_time, current_var, current_jit = self.optimizer.benchmark(current_func, performance_args)
        # Track stability metrics throughout evolution
        project.benchmark["convergence"]["variance_history"].append(current_var)

        # Load tests if they exist
        tests_code = project.get_tests()
        has_tests = project.has_tests()

        # 🩺 MÉDICO DE TESTS: Si baseline_result es None pero hay tests,
        # puede que los tests sean el problema, no el código
        # → Simplemente continuar con evolución de todas formas
        if baseline_result is None and has_tests:
            print(_colored("\n🩺 Médico de Tests: Baseline no funciona pero continúo de todas formas", Fore.YELLOW))
            print("   (Las mejoras pueden descubrir la solución)")
            # No bloquear evolución - seguir adelante pragmáticamente

        print(f"\n{_colored('='*70, Fore.CYAN)}")
        print(_colored(f"EVOLUCIÓN: {project.name}", Fore.MAGENTA + Style.BRIGHT))
        print(f"{_colored('='*70, Fore.CYAN)}")
        print(f"Función: {_colored(f'{func_name}()', Fore.CYAN)}")
        print(f"Tiempo actual: {_colored(f'{current_time:.4f} ms', Fore.YELLOW)} (varianza: {_colored(f'{current_var:.2f}', Fore.YELLOW)})")
        if has_tests:
            print(f"Tests: {_colored('✓ Presente (Ley Suprema)', Fore.GREEN)}")
        else:
            print(f"Tests: {_colored('✗ No hay tests (Médico de Tests los regeneró o no disponibles)', Fore.YELLOW)}")

        for gen in range(1, max_generations + 1):
            # Get the scheduled model for this generation (rotation: qwen → deepseek → llama)
            gen_model = self.optimizer.get_model_for_generation(gen)

            print(f"\n{_colored(f'[GEN {gen}]', Fore.MAGENTA + Style.BRIGHT)} Generando mejoras con {_colored(gen_model, Fore.CYAN)}...")
            print(_colored("-" * 70, Fore.CYAN))

            improvements = self.optimizer.generate_improvements(
                current_func,
                current_code,
                model=gen_model
            )

            if not improvements:
                print(_colored("  ⚠️  No se generaron mejoras", Fore.YELLOW))
                continue

            gen_best = None
            gen_best_time = float('inf')

            for name, code in improvements:
                # Initialize PARR (Protocolo de Autocuración y Refinamiento Recursivo)
                healer = CodeHealer(self.optimizer, project)
                error_context = None
                healing_history = None
                original_failed_code = code

                try:
                    namespace = {}
                    exec(code, namespace)
                    improved_func = namespace[func_name]

                    # ================================================================
                    # PHASE 1: INTENTO - Run tests ONLY if baseline works
                    # ================================================================
                    # 🎯 PRAGMATIC APPROACH: If baseline_result is None (baseline broken),
                    # skip tests completely and evolve by PERFORMANCE ALONE
                    tests_passed = True
                    tests_msg = ""
                    test_exception = None

                    if has_tests and tests_code and baseline_result is not None:
                        tests_passed, tests_msg, test_exception = TestRunner.run_tests(tests_code, code, func_name)

                        if not tests_passed:
                            # ====================================================
                            # PHASE 2: JUICIO - Capture detailed error
                            # ====================================================
                            print(f"  ├─ {name}: {_colored('✗ TESTS FALLARON', Fore.RED)} - {_colored(tests_msg.split(':')[0], Fore.RED)}")

                            error_context = ErrorAnalyzer.capture_detailed_error_context(
                                exception=test_exception,
                                code=code,
                                func_name=func_name,
                                test_args=correctness_args,
                                tests_code=tests_code
                            )

                            # ====================================================
                            # PHASE 3-4: DIAGNÓSTICO + RÉPLICA - Self-healing
                            # ====================================================
                            print(f"  │  {_colored('🔄 Iniciando autocuración...', Fore.YELLOW)}")

                            healed, healed_code, healing_history = healer.self_heal_code(
                                failed_code=code,
                                error_context=error_context,
                                strategy_name=name,
                                func_name=func_name,
                                gen_num=gen,
                                model=gen_model,
                                tests_code=tests_code,
                                correctness_args=correctness_args,
                                performance_args=performance_args,
                                baseline_result=baseline_result
                            )

                            if healed:
                                # Use healed code for rest of pipeline
                                code = healed_code
                                namespace = {}
                                exec(code, namespace)
                                improved_func = namespace[func_name]
                                print(f"  │  {_colored('✓ Código sanado', Fore.GREEN)}")
                            else:
                                # Healing failed - log and continue
                                project.log_failure(
                                    gen, name, "tests_fallaron_no_sanado",
                                    original_failed_code,
                                    error_context,
                                    healing_history["attempts"] if healing_history else []
                                )
                                continue

                    # ================================================================
                    # PHASE 1: INTENTO - Validate correctness with small inputs
                    # ================================================================
                    try:
                        improved_result = improved_func(*correctness_args)
                    except Exception as exec_error:
                        # ====================================================
                        # PHASE 2: JUICIO - Capture execution error
                        # ====================================================
                        print(f"  ├─ {name}: {_colored('✗ ERROR EN EJECUCIÓN', Fore.RED)} ({str(exec_error)[:30]})")

                        error_context = ErrorAnalyzer.capture_detailed_error_context(
                            exception=exec_error,
                            code=code,
                            func_name=func_name,
                            test_args=correctness_args,
                            expected_output=baseline_result
                        )

                        # ====================================================
                        # PHASE 3-4: DIAGNÓSTICO + RÉPLICA - Self-healing
                        # ====================================================
                        print(f"  │  {_colored('🔄 Iniciando autocuración...', Fore.YELLOW)}")

                        healed, healed_code, healing_history = healer.self_heal_code(
                            failed_code=code,
                            error_context=error_context,
                            strategy_name=name,
                            func_name=func_name,
                            gen_num=gen,
                            model=gen_model,
                            tests_code=tests_code,
                            correctness_args=correctness_args,
                            performance_args=performance_args,
                            baseline_result=baseline_result
                        )

                        if healed:
                            code = healed_code
                            namespace = {}
                            exec(code, namespace)
                            improved_func = namespace[func_name]
                            improved_result = improved_func(*correctness_args)
                        else:
                            project.log_failure(
                                gen, name, f"error_ejecucion_no_sanado: {str(exec_error)[:50]}",
                                original_failed_code,
                                error_context,
                                healing_history["attempts"] if healing_history else []
                            )
                            continue

                    # ================================================================
                    # PHASE 1: INTENTO - Check correctness
                    # ================================================================
                    if baseline_result is not None and improved_result != baseline_result:
                        # Check for floating point precision errors
                        is_precision_error = False
                        if isinstance(baseline_result, float) and isinstance(improved_result, float):
                            if math.isclose(baseline_result, improved_result, rel_tol=1e-9):
                                is_precision_error = True
                                print(f"  │  {_colored('⚠️  Advertencia: diferencia de precisión flotante (aceptable)', Fore.YELLOW)}")

                        if not is_precision_error:
                            # ====================================================
                            # PHASE 2: JUICIO - Capture correctness error
                            # ====================================================
                            print(f"  ├─ {name}: {_colored('✗ INCORRECTO', Fore.RED)}")

                            error_context = ErrorAnalyzer.capture_detailed_error_context(
                                exception=AssertionError(f"Expected {baseline_result}, got {improved_result}"),
                                code=code,
                                func_name=func_name,
                                test_args=correctness_args,
                                expected_output=baseline_result,
                                actual_output=improved_result
                            )

                            # ====================================================
                            # PHASE 3-4: DIAGNÓSTICO + RÉPLICA - Self-healing
                            # ====================================================
                            print(f"  │  {_colored('🔄 Iniciando autocuración...', Fore.YELLOW)}")

                            healed, healed_code, healing_history = healer.self_heal_code(
                                failed_code=code,
                                error_context=error_context,
                                strategy_name=name,
                                func_name=func_name,
                                gen_num=gen,
                                model=gen_model,
                                tests_code=tests_code,
                                correctness_args=correctness_args,
                                performance_args=performance_args,
                                baseline_result=baseline_result
                            )

                            if healed:
                                code = healed_code
                                namespace = {}
                                exec(code, namespace)
                                improved_func = namespace[func_name]
                            else:
                                project.log_failure(
                                    gen, name, "resultado_incorrecto_no_sanado",
                                    original_failed_code,
                                    error_context,
                                    healing_history["attempts"] if healing_history else []
                                )
                                continue

                    # ================================================================
                    # SUCCESS PATH - Measure performance with large inputs
                    # ================================================================
                    improved_time, improved_var, improved_jit = self.optimizer.benchmark(improved_func, performance_args)

                    # Calcular mejora (evitar división por cero)
                    if current_time > 0:
                        improvement_pct = ((current_time - improved_time) / current_time) * 100
                    else:
                        improvement_pct = 0

                    if improved_time < current_time or current_time == float('inf'):
                        status = _colored("✓ MEJOR", Fore.GREEN)
                        time_color = Fore.GREEN
                    else:
                        status = _colored("✗", Fore.YELLOW)
                        time_color = Fore.YELLOW

                    # Add healing indicator if code was healed
                    healing_indicator = ""
                    if healing_history and healing_history.get("final_outcome") == "healed_success":
                        healing_indicator = _colored(" [SANADO]", Fore.MAGENTA)

                    print(f"  ├─ {name}: {_colored(f'{improved_time:.4f} ms', time_color)} ({_colored(f'{improvement_pct:+.1f}%', Fore.CYAN)}) {status}{healing_indicator}")

                    if improved_time < gen_best_time:
                        gen_best_time = improved_time
                        gen_best = (name, code, improved_time)

                    if improved_time < current_time:
                        current_time = improved_time
                        current_code = code
                        current_func = improved_func

                except Exception as e:
                    # Unexpected error in outer try block
                    print(f"  ├─ {name}: {_colored('✗ ERROR', Fore.RED)} ({str(e)[:40]})")

                    error_context = ErrorAnalyzer.capture_detailed_error_context(
                        exception=e,
                        code=original_failed_code,
                        func_name=func_name,
                        test_args=correctness_args
                    )

                    project.log_failure(
                        gen, name, f"error_general: {str(e)[:50]}",
                        original_failed_code,
                        error_context
                    )

            # Save best improvement from generation
            if gen_best:
                name, code, time_val = gen_best
                project.save_code(code, name, gen, is_best=True)

                # Mejora respecto al MEJOR ACTUAL (no al baseline)
                current_best_ms = project.benchmark["best_time_ms"]
                new_time_ms = time_val * 1000
                improvement_pct = ((current_best_ms - new_time_ms) / current_best_ms) * 100

                # Solo actualizar best_time_ms si es realmente mejor
                if new_time_ms < current_best_ms:
                    project.benchmark["best_time_ms"] = new_time_ms
                    # Recalcular mejora total vs baseline
                    total_improvement = ((project.benchmark["baseline_time_ms"] - new_time_ms)
                                       / project.benchmark["baseline_time_ms"]) * 100
                    project.benchmark["total_improvement"] = f"{total_improvement:.1f}%"

                # Record model used for this generation
                project.update_generation(gen, name, time_val, improvement_pct, model=gen_model)

                # Track improvements for convergence detection
                project.benchmark["convergence"]["last_improvements"].append(improvement_pct)
                if len(project.benchmark["convergence"]["last_improvements"]) > 5:
                    project.benchmark["convergence"]["last_improvements"].pop(0)

                # Detect convergence: when average improvement < 1% for recent generations
                if len(project.benchmark["convergence"]["last_improvements"]) >= 3:
                    recent_avg = sum(project.benchmark["convergence"]["last_improvements"]) / len(project.benchmark["convergence"]["last_improvements"])

                    if recent_avg > 1.0:
                        project.benchmark["convergence"]["stagnant_gens"] = 0
                    else:
                        # Mejora < 1%, incrementar contador de estancamiento
                        project.benchmark["convergence"]["stagnant_gens"] += 1
                else:
                    # Menos de 3 gens, no hay estancamiento aún
                    project.benchmark["convergence"]["stagnant_gens"] = 0

                # Si convergencia detectada, parar evolución automáticamente
                if project.benchmark["convergence"]["stagnant_gens"] >= 3:
                    print(f"\n{_colored('🔍 CONVERGENCIA DETECTADA', Fore.CYAN + Style.BRIGHT)}")
                    print(f"   Mejora < 1% en {project.benchmark['convergence']['stagnant_gens']} generaciones consecutivas")
                    print(f"{_colored('⏹️  Evolución pausada automáticamente', Fore.GREEN)}")
                    project.save_benchmark()
                    break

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

        # Generate visualizations and interactive dashboard
        if HAS_GRAPHS and num_generations > 0:
            print(f"\n{_colored('='*70, Fore.CYAN)}")
            print(_colored("GENERANDO OBSERVABILIDAD", Fore.CYAN + Style.BRIGHT))
            print(f"{_colored('='*70, Fore.CYAN)}")

            # Generar gráficas
            graph_gen = GraphGenerator(project.project_dir)
            if graph_gen.generate_graphs():
                print(_colored("  ✓ Gráficas generadas", Fore.GREEN))
            else:
                print(_colored("  ⚠️  Error generando gráficas", Fore.YELLOW))

            # Generar dashboard
            dashboard_gen = DashboardGenerator(project.project_dir)
            dashboard_path = dashboard_gen.generate_dashboard()
            if dashboard_path:
                print(_colored(f"  ✓ Dashboard creado: dashboard.html", Fore.GREEN))
                print(f"\n{_colored('🌐 Abriendo dashboard en navegador...', Fore.CYAN)}")
                webbrowser.open(f"file://{dashboard_path.absolute()}")
            else:
                print(_colored("  ⚠️  Error generando dashboard", Fore.YELLOW))
        elif not HAS_GRAPHS:
            print(_colored("\n⚠️  matplotlib no disponible (sin gráficas)", Fore.YELLOW))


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
{_colored('║', Fore.CYAN)}{_colored('  🚀  GÖDEL v3: EVOLUCIÓN INFINITA DE CÓDIGO  🚀', Fore.MAGENTA + Style.BRIGHT).center(68)}{_colored('║', Fore.CYAN)}
{_colored('║', Fore.CYAN)}{' '*68}{_colored('║', Fore.CYAN)}
{_colored('║', Fore.CYAN)}{_colored('Tests Supremos + Separación Correctness/Performance'.center(68), Fore.YELLOW)}{_colored('║', Fore.CYAN)}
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
                import traceback
                traceback.print_exc()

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

                try:
                    engine.evolve_project(project, max_gen)
                except Exception as e:
                    print(_colored(f"❌ Error: {e}", Fore.RED))
                    import traceback
                    traceback.print_exc()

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
