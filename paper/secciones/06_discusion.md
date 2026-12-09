# §6. Discusión (borrador)

*Tesis 1 · Ruta 1 · borrador de la sección 6 · 08-oct-2026*

---

## 6.1. Escala y forma

El resultado principal es que un umbral de `confidence` no transfiere entre implementaciones. Pero el promedio no describe el fenómeno. Al mirar celda a celda aparecen dos capas
distintas, y confundirlas lleva a conclusiones opuestas (documentado en `docs/erratas_especificacion.md`, E2).

**Capa 1, la escala.** Dos definiciones pueden ordenar las decisiones igual y aun así estar en escalas
distintas. `C_max = p` y `C_Jev = (n·p − 1)/(n − 1)` inducen el mismo umbral en orden, de modo que existe un
mapa cerrado `ψ = φ⁻¹` entre ellas. El número no viaja (`|Δ|` mediano de 0.076 en un sentido del par `pmax ↔ jev`
y 0.257 en el otro, nivel `raw`), pero el mapa sí transfiere (0.0013 de mediana, 0.0049 de media). Es la
diferencia entre copiar la cifra y traducirla.

**Capa 2, la forma.** Entre definiciones de clases distintas (`p_max`, entropía, margen) no existe ni
número ni mapa. `pmax → ent` tiene mediana de 0.77: es el caso en que la confianza "alta" de una definición y
la de la otra ordenan las decisiones de forma diferente, no con otra escala. Aquí no hay nada que traducir: el porte directo es una extrapolación inválida.

Por eso el resultado no se puede resumir con una media: la misma
tabla contiene identidades exactas (14 % de las celdas con `n = 2` transfieren bien) y casos extremos (celdas con
`Δ = 0.80` y cobertura 0).

## 6.2. Por qué el orden se preserva y el número no

Sea `f` una transformación creciente de `p_max`. Un umbral `τ` sobre `f(p_max)` selecciona el mismo conjunto
de decisiones que el umbral `f⁻¹(τ)` sobre `p_max`, porque `f` monótona no cambia el orden. Por eso `C_Jev` y
`C_max` (fijado `n`) seleccionan lo mismo con el umbral traducido; `C_mar` también, pero **solo a `n = 2`**,
donde vale `2·p_max − 1`: a `n ≥ 3` el margen depende de las dos probabilidades mayores y no es función de
`p_max`. Pero el valor de `f`
depende de `n` y de la definición, así que la misma cifra `0.7` significa coberturas distintas. Y cuando `f`
deja de ser una función de `p_max` (la entropía usa toda la distribución, no el máximo), ni siquiera
existe el mapa.

La Proposición 1 lo predice; el factor 109× mide el costo de confundir
"mismo orden" con "mismo número".

## 6.3. El umbral como política de abstención

En un sistema que decide, el umbral define cuándo el modelo actúa y cuándo se abstiene. Un umbral trasladado sin mapa cambia la métrica de calibración y la política de abstención. Las celdas de §5.6 lo muestran en su forma extrema: con `q = 0.80` puede terminar actuando en el
0 % de los casos. Para quien integra un modelo tipo Jev, la conclusión práctica es que cada implementación produce un número local, válido dentro de su propia definición; no hay contrato entre implementaciones.

Pero el ecosistema lo trata como si hubiera un contrato entre implementaciones. La revisión de implementaciones (Kev, Laya, AnyJev,
open-decision-ai) muestra que cada una publica su fórmula bajo el mismo nombre y que ninguna documenta la
relación con las demás. Este instrumento mide esa diferencia: cuantifica el error de trasladar el umbral entre implementaciones y entrega el mapa cuando existe. La sobre-confianza ya se había medido dentro de varias implementaciones.

## 6.4. Lo que esto dice de la calibración del ecosistema

La literatura reciente mide la calibración dentro de una definición (por ejemplo, ECE de Laya tal como se
distribuye). Este trabajo mide entre definiciones, que es una pregunta distinta y hasta ahora sin tabla.
Los dos resultados no se contradicen: un modelo puede estar bien calibrado respecto de su propia definición y
aun así ser inutilizable como fuente de umbral para otra. La cifra de §5.7 (el ECE cambia 2.7× según la
definición, sobre el mismo dato) ilustra que buena parte de las discrepancias que se atribuyen al modelo son discrepancias del medidor.

## 6.5. Limitaciones

- **Cobertura de modelos.** Cinco configuraciones de hasta 0.8B, las que se midieron en 6 GB. Los modelos de
  4B a 9B del ecosistema quedan como extensión declarada.
- **Dos grupos ausentes.** `clinc150` en el checkpoint base de Laya (ventana de 512 tokens, 126 de 151
  opciones) y `kev-suites` (no carga en el Hub). Ninguno altera las conclusiones, pero acotan el alcance
  medido a 23 de 25 combinaciones.
- **El mapa existe dentro de clases y a cardinalidad fija.** Las celdas sin mapa (2.520 de 3.564) indican
  que no hay traducción matemática posible; la matriz las marca como tales.
- El control crudo infla el porte directo en las celdas con empates de umbral (modelo sin entrenar,
  salidas saturadas). Por eso la comparación limpia excluye las celdas dominadas por empates y la de
  referencia es la de 312 celdas (109×, nivel `raw`).
- Las definiciones opacas (`act_probability`, `open-decision-ai`) quedaron fuera de la matriz por
  decisión de alcance, ya que no son funciones de la distribución.

## 6.6. Relación con los trabajos previos

Este resultado es un instrumento, y se sostiene aunque otro publique un hallazgo cercano. La calibración
de un modelo puntual (por ejemplo, la medición de Laya tal cual se distribuye) es un hallazgo fechado; la
matriz de transferencia y la librería que la reproduce son infraestructura. El instrumento se apoya en esa literatura y la extiende al eje que le faltaba: el eje entre definiciones.

Las demás aristas del eje (por qué el término de RL no induce calibración, la ablación del objetivo de
entrenamiento, la cartografía del ecosistema, la coherencia frente a la negación) están ocupadas por trabajos
recientes y quedan fuera de esta tesis. Aquí se mide la transferencia de umbrales entre definiciones incompatibles del mismo campo.
