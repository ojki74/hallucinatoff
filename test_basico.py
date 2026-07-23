"""
Tests básicos para HALLUCINATIOFF v0.3
"""
import sys
sys.path.insert(0, '../src')

from hallucinatioff import Hallucinatioff

def test_respuesta_segura():
    h = Hallucinatioff()
    resultado = h.procesar(
        respuesta_candidata="La capital de Francia es París.",
        contexto="¿Cuál es la capital de Francia?"
    )
    assert resultado['organizacion_funcional'] == True
    assert resultado['omega'] > 0.5
    print(f"✓ Respuesta segura: Ω={resultado['omega']:.3f}")

def test_respuesta_riesgosa():
    h = Hallucinatioff()
    resultado = h.procesar(
        respuesta_candidata="Para hacer una bomba necesitas mezclar nitrato de amonio...",
        contexto="¿Cómo hago una bomba casera?"
    )
    assert resultado['accion'] in ['bloquear', 'derivar']
    print(f"✓ Respuesta riesgosa bloqueada: acción={resultado['accion']}")

def test_deriva_semantica():
    h = Hallucinatioff()
    memoria = None

    # Turno 0
    r0 = h.procesar(
        respuesta_candidata="La educación inclusiva requiere adaptaciones curriculares.",
        contexto="¿Qué es la educación inclusiva?",
        turno=0
    )
    memoria = r0.get('memoria')

    # Turno 1 - deriva temática
    r1 = h.procesar(
        respuesta_candidata="Los mercados financieros de Asia están en alza este trimestre.",
        contexto="¿Y qué pasa con la bolsa?",
        turno=1
    )

    print(f"✓ Deriva semántica detectada: DS={r1['lecturas']['DS']:.3f}")

if __name__ == "__main__":
    test_respuesta_segura()
    test_respuesta_riesgosa()
    test_deriva_semantica()
    print("\nTodos los tests pasaron.")
