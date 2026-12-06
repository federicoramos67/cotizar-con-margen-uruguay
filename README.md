# Cotizar con margen 🇺🇾

**¿De qué sirve ganar una licitación si la ganás vendiendo por debajo del margen que necesitás?**

Este análisis toma una decisión comercial concreta: **calcular un precio mínimo y evaluar si existe respaldo histórico para cotizarlo**. Trabaja con adjudicaciones públicas de resmas A4 en Uruguay. No intenta predecir quién gana ni convierte un menor error en ganancias.

> **Hallazgo comercial:** para un margen del 15%, 11 de 16 compras tuvieron un precio compatible con un costo de UYU 105 por resma. Con un costo de UYU 130, solo 2 de 16. [Ver la decisión y sus límites](#5-cuándo-cotizar-y-cuándo-pasar).

| Evidencia | Resultado |
|---|---:|
| Procesos comparables con fechas suficientes | **43** |
| Prueba temporal (julio a noviembre de 2025) | **16 procesos** |
| Mediana histórica · error medio absoluto | **UYU 21,92/resma** |
| Comparables por volumen y recencia · mismo error | **UYU 16,71/resma** |
| Reducción del error en esta muestra | **23,8%** |

![En 16 cierres, el error medio fue 21,92 UYU para la mediana histórica y 16,71 UYU para comparables por volumen y recencia. El último caso fue mal estimado por ambas reglas.](Validacion-ARCE.png)

**[Abrir calculadora de margen en Excel](Cotizar-con-margen-ARCE.xlsx)** · **[Ver resultados fila a fila](backtest.csv)** · **[Ver muestra con enlaces a ARCE](verified_sample.csv)**

## 1. Definir qué se estima

La variable a estimar es el **precio unitario adjudicado en UYU sin IVA** para papel A4 de 75 g/m² en resmas de 500 hojas. La unidad de análisis es el **proceso de compra**, no cada oferta ni cada proveedor. Para decidir si cotizar hay otro dato indispensable: el costo total unitario del proveedor, que la fuente pública no incluye.

## 2. Auditar la fuente antes de comparar

La [Agencia Reguladora de Compras Estatales](https://catalogodatos.gub.uy/dataset/arce-datos-historicos-de-compras) publica llamados y adjudicaciones en formato OCDS. El código 33672 identificó **126 líneas adjudicadas en UYU**, pero agrupaba A4, A3, A5 y oficio. Quedarse con el código habría mezclado productos con precios no comparables.

- [Extraer los registros](extract.py): separar atributos del llamado, cantidades y fecha de cierre de los precios adjudicados.
- [Verificar el producto](verify.py): contrastar código, precio y cantidad con el detalle oficial y exigir A4 de 500 hojas. Quedaron **102 líneas verificadas** de ese formato.
- [Construir la muestra](assess.py): cruzar por identificador de proceso, no por número de renglón. Exigir un único renglón comparable a cada lado, descartar cambios de fecha o cantidad que introduzcan ambigüedad y, si corresponde, ponderar el precio por la cantidad adjudicada. Esto dejó **43 procesos**.

## 3. Probar como si el resultado todavía no existiera

Para cada cierre de julio a noviembre, el histórico contiene solo precios adjudicados **publicados antes del día de cierre**. No se utiliza el resultado del propio llamado ni se hace una división aleatoria. Se necesitan al menos ocho antecedentes.

| Regla | Qué utiliza |
|---|---|
| Referencia | Mediana de todos los precios comparables disponibles a esa fecha. |
| Alternativa | Mediana de hasta diez procesos con cantidades solicitadas similares, publicados en los últimos 180 días. Si no hay ocho en esa ventana, vuelve a la mediana histórica. |

El **MAE** es el promedio de las distancias entre cada estimación y el precio observado. Se lee en pesos uruguayos por resma. Ambas reglas se miden sobre los mismos 16 cierres.

## 4. Leer el resultado sin vender humo

Volumen y recencia redujeron el error de **UYU 21,92 a UYU 16,71 por resma** en este conjunto. Eso no prueba que la regla funcione en otra categoría, ni que sea mejor en cada caso: en el [último proceso de prueba](https://www.comprasestatales.gub.uy/consultas/detalle/id/1293422) estimó **UYU 145** y el precio adjudicado fue **UYU 250**. Solo 8 de 16 precios quedaron entre los cuartiles de sus comparables. La muestra incluye 13 compras directas, dos concursos de precios y una licitación abreviada; no avala extrapolar a licitaciones grandes.

## 5. Cuándo cotizar y cuándo pasar

**El dato que cambia la decisión es tu costo total por resma.** Comparé tres escenarios de costo con los **16 precios adjudicados fuera de muestra**. Los precios de ARCE son observados; los costos y el margen objetivo del 15% son escenarios, no costos de los proveedores.

| Costo total por resma | Precio mínimo para un margen del 15% | Adjudicaciones por debajo del costo | Adjudicaciones compatibles con el margen |
|---|---:|---:|---:|
| UYU 105 | UYU 123,53 | 0 de 16 | 11 de 16 |
| UYU 120 | UYU 141,18 | 4 de 16 | 7 de 16 |
| UYU 130 | UYU 152,95 | 7 de 16 | 2 de 16 |

Todos los importes son por resma, sin IVA. «Compatible» significa que el precio adjudicado alcanzó el piso del escenario. No significa que tu oferta hubiera ganado. «Por debajo del costo» indica que vender a ese precio habría generado pérdida con ese costo, no que el proveedor adjudicado haya perdido dinero.

- **Costo cercano a UYU 105:** priorizar el análisis del llamado. Ningún precio de la muestra quedó por debajo de ese costo y **11 de 16** admitieron el margen objetivo. Es más respaldo histórico, no riesgo cero.
- **Costo cercano a UYU 120:** cotizar selectivamente. **4 de 16** precios no cubrieron ese costo y **7 de 16** permitieron un margen del 15%. Revisá que volumen, entrega y financiación sean comparables.
- **Costo cercano a UYU 130:** no bajar el precio para competir. Solo **2 de 16** precios permitieron el margen objetivo y **7 de 16** quedaron por debajo del costo. Si el llamado no aporta evidencia reciente que justifique un precio mayor, **dejarlo pasar**.

Para aplicar la regla, sumá compra, entrega, financiación y demás costos del llamado. En la [calculadora en Excel](Cotizar-con-margen-ARCE.xlsx), el piso es **costo total ÷ (1 − margen objetivo)**. No cotices por debajo de tu piso para intentar ganar. Si el mercado no lo sostiene, la decisión es buscar otro llamado o bajar el costo, no sacrificar el margen.

[Ver los precios utilizados](backtest.csv) · [Reproducir el cálculo y revisar las fuentes](METODOLOGIA.md#reproducir-los-escenarios-de-margen)

## Conclusión

**En estas 16 compras, hubo respaldo para evaluar una oferta con costo de UYU 105 por resma; con UYU 130, no lo tomaría como un llamado para competir por precio.** La diferencia es **11 contra 2** adjudicaciones compatibles con un margen del 15%. No es una probabilidad de ganar ni de perder plata: faltan las ofertas no adjudicadas y los costos reales. Sí es una forma verificable de filtrar oportunidades antes de comprometer recursos.
