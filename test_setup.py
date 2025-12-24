#!/usr/bin/env python3
"""
Script para verificar que todo está configurado correctamente
"""

import sys
import subprocess

def test_imports():
    """Verifica que los imports funcionan"""
    print("\n🔍 Verificando imports...")
    
    try:
        import crewai
        print("  ✓ crewai")
    except ImportError as e:
        print(f"  ✗ crewai: {e}")
        return False
    
    try:
        import ollama
        print("  ✓ ollama")
    except ImportError as e:
        print(f"  ✗ ollama: {e}")
        return False
    
    try:
        from godel import GödelOptimizer
        print("  ✓ godel.GödelOptimizer")
    except ImportError as e:
        print(f"  ✗ godel: {e}")
        return False
    
    return True


def test_ollama():
    """Verifica que Ollama esté corriendo"""
    print("\n🔌 Verificando Ollama...")
    
    try:
        import requests
        response = requests.get("http://localhost:11434/api/tags")
        
        if response.status_code == 200:
            data = response.json()
            models = [m['name'].split(':')[0] for m in data.get('models', [])]
            
            if models:
                print(f"  ✓ Ollama corriendo")
                print(f"  ✓ Modelos disponibles: {', '.join(models)}")
                return True
            else:
                print("  ✗ Ollama corriendo pero sin modelos")
                print("    Ejecuta: ollama pull mistral")
                return False
        else:
            print("  ✗ Ollama no responde")
            return False
            
    except Exception as e:
        print(f"  ✗ Ollama no está corriendo")
        print(f"    Ejecuta en otra terminal: ollama serve")
        return False


def test_godel():
    """Prueba el sistema Gödel"""
    print("\n⚡ Probando Gödel...")
    
    try:
        from godel import GödelOptimizer
        import time
        
        def test_func(n):
            result = 0
            for i in range(n):
                result += i
            return result
        
        optimizer = GödelOptimizer("test_project")
        baseline = optimizer.benchmark(test_func, 100, iterations=3)
        print(f"  ✓ Gödel funciona (benchmark: {baseline*1000:.4f} ms)")
        return True
        
    except Exception as e:
        print(f"  ✗ Error en Gödel: {e}")
        return False


def main():
    """Ejecuta todos los tests"""
    print("""
    ╔════════════════════════════════════════════════════════════╗
    ║                  VERIFICACIÓN DEL SETUP                   ║
    ║                                                            ║
    ║              Gödel + Ollama + CrewAI                      ║
    ╚════════════════════════════════════════════════════════════╝
    """)
    
    results = []
    
    # Test imports
    results.append(("Imports", test_imports()))
    
    # Test Ollama
    results.append(("Ollama", test_ollama()))
    
    # Test Gödel
    results.append(("Gödel", test_godel()))
    
    # Resumen
    print("\n" + "="*70)
    print("RESUMEN")
    print("="*70)
    
    all_ok = True
    for name, result in results:
        status = "✓ OK" if result else "✗ ERROR"
        print(f"{status:8} {name}")
        if not result:
            all_ok = False
    
    if all_ok:
        print("\n" + "✓"*35)
        print("✓ TODO ESTÁ CONFIGURADO CORRECTAMENTE")
        print("✓"*35)
        print("\nPuedes ejecutar:")
        print("  python godel_interactive_crew.py")
        return 0
    else:
        print("\n" + "✗"*35)
        print("✗ HAY PROBLEMAS CON LA CONFIGURACIÓN")
        print("✗"*35)
        print("\nVerifica los errores arriba")
        return 1


if __name__ == "__main__":
    sys.exit(main())
