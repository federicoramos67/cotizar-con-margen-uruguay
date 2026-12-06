# Cotizar con margen 🇺🇾

**¿De qué sirve ganar una licitación si la ganás vendiendo por debajo del margen que necesitás?**

Este caso de portafolio toma una decisión comercial concreta: **calcular un precio mínimo y evaluar si existe respaldo histórico para cotizarlo**. Trabaja con adjudicaciones públicas de resmas A4 en Uruguay. No intenta predecir quién gana ni convierte un menor error en ganancias.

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

## 5. Convertir la evidencia en una decisión

En la [calculadora](Cotizar-con-margen-ARCE.xlsx), ingresá **costo total unitario sin IVA** y **margen objetivo sobre la venta**. El precio mínimo es **costo total ÷ (1 − margen objetivo)**. La planilla lo compara con la distribución histórica de la muestra, no con una cotización vigente.

- **Dentro o por debajo de la referencia central:** vale la pena revisar el llamado y sus condiciones.
- **Por encima de la referencia central:** buscá comparables recientes de volumen y entrega similares.
- **Por encima del cuartil alto:** no bajes del precio que protege tu margen solo para competir; verificá si el pliego justifica un precio distinto.

No se observan costos de los proveedores, todas las ofertas perdedoras ni la probabilidad de adjudicación. La diferencia entre estimaciones **no es ahorro ni rentabilidad realizada**.

## Reproducir el análisis

Con Python 3.12, desde la carpeta del repositorio:

```bash
python -m pip install -r requirements.txt
python -m unittest -v
python assess.py
python deliver.py salida
```

Las tablas de entrada verificadas están incluidas. [Ver fuente, control de calidad y pasos de reextracción](METODOLOGIA.md). Para evaluar el uso comercial, el siguiente paso sería validar en un período nuevo y en otro producto, sin reajustar la regla a los mismos 16 resultados.
