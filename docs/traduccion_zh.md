# Revisión del chino simplificado

Notas de trabajo para mantener el paquete `zh` alineado con el original y con las versiones anteriores.

## Alcance

- `data/idiomas/zh/`: `textos.json`, `palabras.json`, `mando_teclas.json`, `idioma.json`.
- `data/docs/*_zh.html`: manual, teclas, editor de mods, servidor, cambio de sonidos y novedades.
- `traduccion/zh/`: `zh.json`, `correcciones.json`, lotes de `hechos/`, `mods/*.json` y los README del paquete.
- Los textos de los cuatro mods incluidos se revisan en `traduccion/zh/mods/`.

## Fuente de verdad

La referencia principal es el texto español de `traduccion/origen.json` y de los datos del juego. El inglés se usa para desambiguar términos y para comprobar que un cambio no altera el sentido. Las otras lenguas del proyecto sirven como contraste de nombres propios y fórmulas fijas, no como fuente.

El chino publicado por una versión nueva no se toma como base. La base es el paquete chino revisado de la versión anterior; los textos nuevos o modificados se traducen de nuevo desde el español. Así se evita arrastrar traducciones automáticas o frases extrañas introducidas en la versión nueva.

## Criterios de redacción

- Se conservan los nombres de lugar, persona, banda, empresa, periódico, vehículo y arma ya fijados en el paquete anterior. Si una versión nueva introduce un nombre, se busca primero su forma en español y se comprueba que no choque con otro existente.
- No se dejan palabras, nombres ni frases en español o inglés dentro de un valor traducible. Las excepciones son los identificadores que el motor necesita para funcionar: rutas, nombres de campo, identificadores de sonido, de banda, de vehículo, de animación, extensiones de archivo, nombres de marcas y combinaciones de teclas.
- Las frases se adaptan al orden natural del chino. Se evitan las construcciones copiadas del español, los pronombres redundantes y las expresiones abstractas que no aportan información.
- Se respetan los marcadores de posición (`{nombre}`, `%s`, `%d`, `{o}`, `[o|a]`, etc.). Los marcadores de género y número se omiten solo cuando el chino no los necesita; nunca se elimina un marcador que el motor sustituye.
- El nombre del protagonista se escribe «丹尼» y el nombre completo «丹尼·罗卡». `juego/vida.py`, `juego/voces.py` y `juego/vozgen.py` reconocen tanto `Dani` como «丹尼» al sustituir el nombre personalizado; `pruebas/test_184_chino.py` comprueba la forma china.
- Las erratas evidentes del original, los nombres de bando o de unidad cruzados y las copias mal pegadas se corrigen en la traducción siguiendo el criterio del proyecto. Las variantes ortográficas que no cambian el significado se conservan y se anotan.

## Procedimiento

1. Fijar el paquete chino revisado de la versión anterior como base y guardar una copia.
2. Extraer las claves nuevas y las que hayan cambiado respecto a esa base.
3. Traducir desde el español, con el inglés como contraste, y reutilizar la memoria solo cuando la frase fuente sea equivalente.
4. Revisar los lotes de `hechos/`, los mods y las guías HTML con el mismo criterio.
5. Ejecutar las comprobaciones de paridad y de estructura antes de instalar.
6. Anotar en los README del paquete el número de entradas, el SHA-256 y las decisiones de terminología relevantes.

## Comprobaciones

- `textos.json` y `origen.json` tienen el mismo número de claves, sin faltas, sobrantes ni valores vacíos.
- `traduccion/zh/zh.json` coincide con `data/idiomas/zh/textos.json`.
- Los marcadores de posición y los formatos `%s`/`%d` se conservan.
- Las guías HTML mantienen la misma secuencia de etiquetas que la versión inglesa, salvo los bloques generados por el juego.
- Los catálogos de los mods conservan el orden de claves de la versión inglesa y no tienen valores vacíos.
- Las pruebas de chino del proyecto pasan; si el entorno no tiene las dependencias completas, se ejecutan al menos las comprobaciones estáticas y las pruebas manuales de sustitución del nombre.

## Sincronización

Los cambios se preparan en una rama propia y se describen en un issue con el alcance, las comprobaciones realizadas y la versión de origen. El issue no repite estas notas: solo indica qué recursos se actualizan y qué revisión se ha hecho.
