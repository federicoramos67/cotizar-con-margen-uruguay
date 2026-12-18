# Cotizar con margen | Uruguay

**Decisión:** ¿el precio mínimo que protege tu margen es razonable frente a adjudicaciones comparables? Caso acotado: papel A4 75 g/m², resmas de 500 hojas en compras públicas uruguayas. No es un predictor de ganar ni un sistema de cotización automática.

## Resultado reproducido
- De 126 líneas adjudicadas en UYU para el código 33672, 102 se confirmaron como A4 de 500 hojas en sus fichas oficiales. El resto eran otros formatos. Quedaron 43 procesos con comparabilidad y fechas suficientes bajo las reglas del estudio.
- 16 cierres entre julio y noviembre de 2025: 13 compras directas, 2 concursos de precios y 1 licitación abreviada.
- Error absoluto promedio en UYU/resma sin IVA: 21,92 para la mediana disponible al cierre frente a 16,71 para comparables por volumen y recencia (23,8% menos en esta muestra).
- Solo 8 de 16 precios cayeron dentro del rango intercuartílico de comparables. No es un intervalo de predicción formal. El resultado no está validado para otras categorías ni solo para licitaciones; no demuestra ahorro ni beneficio realizado.
- Los datos no contienen el costo del oferente. Sin costo total y condiciones de la oferta, no se emite recomendación de rentabilidad. El costo y margen del Excel se ingresan sin IVA y en la misma unidad.

## Reproducir desde las tablas de evidencia
Python 3.12 con [uv](https://docs.astral.sh/uv/). En la carpeta del proyecto:

```bash
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run pytest -q
uv run python assess.py --check
uv run python assess.py
uv run python deliver.py
```

El entorno se fija en `uv.lock`. `assess.py` genera también `discard_audit.csv` y actualiza el bloque de hallazgos del README; `--check` detecta si está desactualizado sin escribir. `deliver.py` regenera el Excel y el gráfico enlazados; admite `salida` como argumento para producir otra copia.

'checked_awards.csv' conserva los precios y cantidades, la verificación del formato y los enlaces a las fichas. Se sustituyeron los identificadores de proveedor por identificadores internos de grupo. Las fechas se comparan por día, usando solo resultados publicados antes del día de cierre. Si el archivo contiene cambios en plazo o cantidad para un proceso, se descarta de la prueba.

## Volver a extraer desde la fuente
1. Descargar **Compras 2025** desde el [Catálogo de ARCE](https://catalogodatos.gub.uy/dataset/arce-datos-historicos-de-compras) y guardarlo como `2025.zip`. SHA-256 de la copia usada: `7c0b8ed906118bf2316562702ee9627e7332acdb8853f4b5beee5abf0c302f42`.
2. Ejecutar `uv run python extract.py 2025.zip` y `uv run python verify.py`. Requiere curl para consultar fichas públicas. La extracción puede cambiar si ARCE actualiza las fichas; la evidencia congelada reproduce los números entregados. Después de reextraer, regenerar primero con `uv run python assess.py` y comprobar después con `--check`; un cambio genuino de fuentes puede cambiar los hallazgos.
3. Ejecutar los comandos de prueba y entrega anteriores.

Notas: El identificador del renglón no es estable entre llamado, adjudicación y ficha. La verificación exige una coincidencia sin ambigüedad de código, precio y cantidad en el detalle. Para enlazar con el llamado se exige un único renglón del código en cada lado y no se equiparan los IDs de renglón de ambos sistemas. El precio observado por proceso es un promedio ponderado si hubo más de una adjudicación compatible dentro del mismo renglón. No se presume que un llamado adjudicado fue pagado. Los montos son nominales; no se ajusta por inflación ni modalidad de compra. La publicación hasta diciembre de 2025 puede omitir adjudicaciones tardías de los últimos cierres.

## Reproducir los escenarios de margen

Se usan exclusivamente las **16 filas** de `backtest.csv`. Un precio estrictamente menor al costo es una pérdida unitaria en el escenario. Un precio igual o superior al piso preserva el margen objetivo, suponiendo que ese costo sea completo. El piso se redondea hacia arriba al centésimo para no subcotizar el objetivo.

```python
import csv
from decimal import Decimal, ROUND_CEILING

with open("backtest.csv", encoding="utf-8", newline="") as f:
    precios = [Decimal(fila["actual"]) for fila in csv.DictReader(f)]
assert len(precios) == 16

margen = Decimal("0.15")
for costo in map(Decimal, ("105", "120", "130")):
    piso = (costo / (1 - margen)).quantize(Decimal("0.01"), rounding=ROUND_CEILING)
    debajo_del_costo = sum(p < costo for p in precios)
    alcanza_el_margen = sum(p >= piso for p in precios)
    print(costo, piso, debajo_del_costo, alcanza_el_margen)
```

Resultado: `105 123.53 0 11`, `120 141.18 4 7`, `130 152.95 7 2`. Son frecuencias observadas bajo costos ilustrativos, no probabilidades de adjudicación ni retornos comprobados.
