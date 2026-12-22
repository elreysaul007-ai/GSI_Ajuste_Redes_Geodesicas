# Control IGM, épocas e INRA

## Dos épocas
- **Época 2010**: monografías antiguas de la red MARGEN, de marzo de 2010 (UYNI, septiembre de 2011).
- **Época 2024**: monografías nuevas, **ITRF2020, época 2024.871233**.

Desplazamiento 2010 → 2024, calculado con las dos monografías de cada estación:

| Estación | ΔEste (cm) | ΔNorte (cm) | Δh (cm) |
|---|---|---|---|
| BLPZ | 2.2 | 16.5 | 3.9 |
| CBMB | 3.2 | 16.8 | 2.9 |
| TPZA | 11.9 | 19.9 | 3.8 |
| URUS | 5.0 | 17.2 | 2.3 |
| UYNI (desde 2011) | 11.3 | 22.1 | 1.5 |

El Norte cambia unos 17 a 22 cm, y el Este depende de la zona. Consecuencias:
- Todas las bases de un ajuste van en la **misma época**. Mezclarlas mete decenas de centímetros que el ajuste reparte entre los puntos.
- La época se escribe en la monografía y en el informe.
- No pasar de una época a otra restando un promedio: se reajusta con el control de la otra época.
- Para enlazar con un trabajo anterior, usar la época de ese trabajo.

## Comprobar la monografía
Las geodésicas y las ECEF de una misma monografía deben coincidir a menos de 1 mm. `scripts/verificar_monografia.py` lo comprueba. Errores ya vistos: segundos de longitud de la época 2010 copiados en la 2024 (3 cm en Este), signos y zonas cambiadas.

## Alturas en la monografía
- **Altura de antena en posproceso: 0.** La coordenada del IGM ya está referida al ARP. La altura física de 2 a 3 m de las monografías antiguas no se escribe en el programa.
- La **"ALT. GEOM."** es de otro modelo: puede diferir unos 3 m de EGM2008 o venir en 0. No usarla como ortométrica. H = h − N con EGM2008.

## Antenas y zona de las estaciones
| Estación | Antena NGS | Zona UTM |
|---|---|---|
| BLPZ, CBMB, UYNI | TRM41249.00 NONE | 19S |
| BSUC, TRDD, TPZA | TRM41249.00 NONE | 20S |
| BCOR | TRM57971.00 NONE | 19S |
| SJCH | TRM57971.00 NONE | 20S |
| URUS | LEIAT504GG LEIS | 19S |

Confirmar siempre con la cabecera RINEX del día: las antenas se cambian.

## INRA (SETMIN)
La red del INRA **no está ajustada a la red IGM**; en Cochabamba difiere entre 0.2 y 0.7 m. Una solución INRA se amarra solo a puntos INRA, se rotula `(SETMIN - INRA)` y se entrega aparte. No sirve como control de una solución IGM ni al revés.
