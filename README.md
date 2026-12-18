# Cotizar con margen 🇺🇾

**Una decisión comercial respaldada por datos, no una promesa de adjudicación.**

Cruzo el precio mínimo que deja margen con precios de compras públicas comparables de Uruguay. El caso usa resmas A4 de 500 hojas, 75 g/m², en UYU sin IVA. Python valida fuentes y evalúa reglas sin mirar el futuro; Excel permite ingresar costo total y margen sin correr código.

**Para evaluar el trabajo:** [abrí la calculadora Excel](Cotizar-con-margen-ARCE.xlsx), [revisá las predicciones](backtest.csv), [auditá las fuentes](verified_sample.csv) y [consultá los descartes](discard_audit.csv).

![Comparación temporal y error medido en esta muestra](Validacion-ARCE.png)

<!-- findings:start -->
## Hallazgos reproducidos

Muestra comparable: **43 procesos**; prueba temporal: **16 procesos**.

MAE histórico: **21.92 UYU/resma**. MAE volumen + recencia: **16.71 UYU/resma**.
Reducción en esta muestra: **23.77%**.
Entre P25 y P75: **8 de 16**. No es un intervalo calibrado.

| Costo ilustrativo | Piso con margen 15% | Bajo costo | Compatible con margen |
|---|---:|---:|---:|
| UYU 105 | UYU 123.53 | 0 de 16 | 11 de 16 |
| UYU 120 | UYU 141.18 | 4 de 16 | 7 de 16 |
| UYU 130 | UYU 152.95 | 7 de 16 | 2 de 16 |

### Trazabilidad de descartes

Cada fila aplica al saldo de la anterior **dentro de su etapa**. No sumar unidades diferentes. La agregación de proveedores en un renglón no es un descarte.

Puente de unidades: 102 líneas elegibles se agregan en 101 renglones (no es pérdida de datos); luego quedan 93 renglones de procesos con ítem único antes del cruce.

| Etapa | Unidad | Motivo | Entrada | Descarte | Salida |
|---|---|---|---:|---:|---:|
| adjudicaciones | líneas | producto no verificado comparable | 126 | 24 | 102 |
| adjudicaciones | líneas | versión repetida de adjudicación | 102 | 0 | 102 |
| adjudicaciones | líneas | identificador o publicación inválido | 102 | 0 | 102 |
| adjudicaciones | líneas | cantidad o precio inválido | 102 | 0 | 102 |
| renglones adjudicados | renglones agregados | más de un ítem por proceso | 101 | 8 | 93 |
| llamados | snapshots | identificador o fecha inválida | 108 | 0 | 108 |
| llamados | snapshots | cantidad solicitada inválida | 108 | 0 | 108 |
| llamados | snapshots | ítem, fecha o cantidad cambiante | 108 | 46 | 62 |
| llamados | snapshots | snapshot no anterior al cierre | 62 | 0 | 62 |
| llamados | snapshots | snapshot anterior redundante | 62 | 0 | 62 |
| cruce | procesos | sin llamado elegible | 93 | 50 | 43 |
| cruce | procesos | publicación anterior al cierre | 43 | 0 | 43 |

El cruce comienza con un renglón por proceso de adjudicación elegible. Los snapshots no se suman a los procesos. Costos y margen son escenarios: no observamos costos reales ni ofertas perdedoras.
<!-- findings:end -->

## Método y decisión

- Verifico el producto contra el detalle oficial, no solo el código de catálogo 33672. [Metodología y procedencia](METODOLOGIA.md).
- Conservo únicamente procesos con un renglón comparable por lado y fechas/cantidades consistentes. Versiones repetidas de una adjudicación se excluyen completas; proveedores distintos del mismo renglón se ponderan por cantidad.
- Para cierres de julio a noviembre de 2025, exijo ocho antecedentes publicados antes del día del cierre. Base: mediana histórica. Alternativa: hasta diez procesos cercanos por volumen en 180 días; con pocos antecedentes, vuelve a la historia disponible.
- El piso comercial es **costo total ÷ (1 − margen)**, redondeado **hacia arriba al centésimo** tanto en los escenarios como en el Excel. Si los comparables no lo sostienen, revisá entrega, financiación y evidencia reciente antes de comprometerte. Un escenario compatible no significa que tu oferta hubiera ganado.

## Reproducir localmente

Requiere [uv](https://docs.astral.sh/uv/) y Python 3.12 (uv puede instalarlo). Desde esta carpeta:

```bash
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run pytest -q
uv run python assess.py --check
uv run python assess.py
uv run python deliver.py
```

`assess.py` regenera muestra, backtest, auditoría y únicamente el bloque de hallazgos entre marcadores. `--check` recalcula desde los CSV incluidos y falla si ese bloque está desactualizado, sin escribir. `deliver.py` genera Excel y PNG en la carpeta actual; admite otra carpeta como argumento. `requirements.txt` queda por compatibilidad; el entorno reproducible usa `pyproject.toml` y `uv.lock`.

En Git Bash con un `PYTHONPATH` externo heredado, prefijá los comandos con `PYTHONPATH='' PYTHONIOENCODING=utf-8` para evitar módulos ajenos al entorno. NumPy se restringe a <2.3 por advertencias de compatibilidad temporal con pandas 2.x; las versiones efectivas quedan bloqueadas.

## Alcance y límites

La reproducción usa **solo los CSV incluidos**, sin consultar ARCE ni servicios pagos. No revalida disponibilidad actual de las fuentes. Muestra pequeña y observacional: no mide causalidad, ganancias ni probabilidad de ganar; faltan costos reales, ofertas perdedoras y condiciones vigentes. P25–P75 es descriptivo, no una garantía. La comparación no está ajustada por inflación o modalidad.

El workflow `.github/workflows/quality.yml` queda preparado localmente con sync bloqueado, lint, formato, pruebas y generación. **No fue ejecutado en GitHub.** Las verificaciones locales y los ciclos RED/GREEN están en `logs/`.
