# Ágora v0.10.8 — BLOCK 09 RC9 (pendiente de validación Windows)

## BLOCK 09 RC9 — lectura de tinta adaptativa y fecha de realización
- Actualización acumulativa desde RC6: conserva RC7 (ordenación A–Z, Z–A, recientes, antiguos en bibliotecas y registros) y RC8 (detector geométrico alternativo gratuito y compatibilidad WebP). Plan de estudio en pausa, sin cambio de dependencias ni de base de datos.
- La nueva comprobación de casillas circulares A/B/C utiliza muestras de impresión de la propia página, alineación por casilla, contraste local, forma, tinta residual y separación cromática. Solo recupera pendientes cuando existe evidencia suficiente. Distingue el blanco real de marcas, correcciones y anotaciones; las anotaciones manuscritas junto al número y los casos de solo tinta roja deben revisarse. No memoriza respuestas ni utiliza servicios externos de pago. Si falla la comprobación suplementaria se conserva el resultado del lector anterior.
- La lectura por modelo aprendido y la universal combinan sus propuestas por numeración verificada cuando se activa la segunda ruta: se conservan las lecturas compatibles y se señalan desacuerdos, tachaduras y marcas múltiples. No se sustituye toda una lectura solo por ofrecer más resultados.
- Fecha de realización opcional en Configuración de ambos correctores (DD/MM/AAAA, no posterior a hoy). Se guarda automáticamente con el intento, no con la solución, y se puede corregir después desde Mis simulacros sin perder respuestas ni resultados. Mis simulacros, Repasar respuestas y Mi progreso muestran esa fecha y la usan en ordenación, filtros temporales y gráficas. Los antecedentes no fechados se identifican como «Sin fecha»; en las gráficas y filtros se mantiene su fecha de guardado como referencia explícita para no perder historial. Entrenamiento guarda automáticamente la fecha de inicio. Archivos y documentos mantienen sus propias fechas de incorporación.
- Prueba local con 15 fotos aportadas: 1.134 posiciones localizadas, 1.052 propuestas y 82 pendientes (antes, 1.016 propuestas y 118 pendientes). Una hoja parcialmente usada recupera 40/40 blancos finales y otra 20/22. Son cifras de cobertura, no un porcentaje comprobado de respuestas correctas. En una tanda de 17 archivos (15 fotos y dos repeticiones), cero errores de importación/lectura; ambas repeticiones devuelven exactamente las mismas marcas. Las fotos no se distribuyen en los ZIP. La geometría incompleta, las tachaduras, las marcas múltiples y los desacuerdos continúan requiriendo revisión.
- Validación: batería local de 415 pruebas (414 superadas, una omitida); después de la integración final de la combinación de lecturas, 5 pruebas dirigidas adicionales, todas superadas (incluye 1 caso nuevo de desacuerdo entre lectores). Pruebas sintéticas con respuestas conocidas e impresión de color y monocroma, recuperación de pendientes/verdaderos blancos, protección de anotaciones y pruebas de modificación de fecha de simulacros ya corregidos. Inicio de la ventana local correcto. La prueba integral del ejecutable necesita el modelo MiniLM que GitHub Actions descarga durante la compilación; no está presente en este entorno. Pendiente compilar y validar Windows. No puede garantizarse el reconocimiento de cualquier fotografía.
- Actualización: si aún estás en RC6, usa SOLO el ZIP acumulativo DESDE_RC6 y sustituye los archivos respetando las carpetas. El completo sirve para otras versiones o una copia limpia del código. No borres los datos locales.

---

# Ágora v0.10.7 — BLOCK 09 RC8 (pendiente de validación Windows)

## BLOCK 09 RC8 — lector OMR independiente, compatibilidad WebP y ordenación acumulada
- Base íntegra RC7, acumulativa desde RC6: conserva la ordenación de bibliotecas y simulacros, el autoguardado, el cronómetro y las bases de datos; plan de estudio en pausa. Sin cambios de dependencias ni de esquema local.
- Motor óptico alternativo gratuito y local basado en transformada de Hough de círculos (OpenCV), ajuste robusto de centros, paso y curvatura por columna y evidencia distribuida por fila. Recupera el formato de cuatro columnas de 30 filas y tres columnas de tres reservas cuando fallan las rutas anteriores, incluidas contradicciones de numeración. No hay respuestas memorizadas ni características específicas por archivo. Para reservas, permite reconstruir la posición de un círculo deteriorado cuando el resto de la rejilla está suficientemente confirmado. Mantiene el lector previo para otras geometrías y las lecturas válidas. Las marcas dudosas quedan pendientes; no se aceptan numeraciones contradictorias ni columnas ausentes. No sustituye Tesseract ni utiliza servicios externos.
- El importador admite imágenes WebP en PC, móvil y documentos de biblioteca; se conserva el original. La prueba del EXE en CI comprueba también la disponibilidad real del decodificador y el detector alternativo.
- Validación local Linux/Qt offscreen con dependencias fijadas: 111 pruebas dirigidas superadas, más la nueva prueba independiente en impresión monocroma (112 distintas). Las 13 fotos anteriores se leen juntas con 1.005 posiciones y 900 propuestas, idénticas a RC6; 105 pendientes. Las dos fotos nuevas se leen a través de la interfaz gráfica en una sola tanda (120+9, 116 propuestas, 13 pendientes); al volver a importar las mismas dos hojas el resultado es idéntico y no se muestran avisos. Repeticiones en WebP y JPG: 6 archivos reconocidos sin error. Forzando que el detector anterior falle, el nuevo localiza las 129 posiciones y ofrece 113 propuestas; las restantes quedan pendientes. En pruebas independientes sintéticas, la geometría incompleta se rechaza y no hay propuestas contradictorias con la clave generada en los dos casos de impresión color y monocroma (algunas marcas quedan pendientes). Las 15 fotos privadas no forman parte del ZIP.
- En la copia local RC6 también podía localizar las dos fotos nuevas cuando se pasaban ya decodificadas al lector, pero rechazaba su extensión WebP en el importador. No se ha reproducido exactamente el error observado en el ordenador del usuario, ni un fallo acumulativo. Los resultados son propuestas, no una verificación exhaustiva de la clave manuscrita. No se garantiza reconocer cualquier formato o foto: se requiere evidencia geométrica suficiente, y algunas marcas y tachaduras deben revisarse. Falta compilar y validar el EXE Windows.
- Actualización: si todavía no has instalado RC7 y tienes RC6, usa el ZIP acumulativo DESDE_RC6 y sustituye los archivos respetando las carpetas. Si partes de otra revisión, usa el completo. Compila en el workflow existente sin borrar los datos locales.

---

# Ágora v0.10.6 — BLOCK 09 RC7 (pendiente de validación Windows)

## BLOCK 09 RC7 — ordenación de bibliotecas y simulacros
- Base: RC6 validada por el usuario. Selector común de orden por fecha ascendente/descendente y nombre A–Z/Z–A en las cuatro bibliotecas de Mi temario, Mis simulacros, Repasar respuestas (por simulacro y tema), Mi progreso (comparativa y temas), Entrenamiento (en curso y corregidos) y los selectores de soluciones, enunciados y temas. Se conserva «Número de tema» y el orden temporal de las gráficas, las preguntas y las actividades programadas. Los modelos incluidos de fábrica no tienen fecha de incorporación: se pueden ordenar por nombre; en los modos por fecha conservan su orden original.
- La fecha corresponde a la incorporación de documentos y al último guardado de simulacros y entrenamientos, según los datos que ya usa RC6. Fechas desconocidas al final en ambas direcciones; orden natural de títulos numerados y normalización de acentos. Mis modelos y Mis enunciados muestran fechas legibles. Los ajustes de orden se mantienen al cambiar de vista durante la sesión, sin persistir preferencias al cerrar.
- Los selectores retienen las identidades de documentos y temas; cambiar de orden no aplica otra clave, no modifica respuestas ni notas, no guarda el intento y no inicia la indexación de temas. La selección de un tema para el plan de estudio también dispone del orden común; no se modifica la planificación.
- Se preservan las implementaciones del lector, clasificación semántica, cronómetro, guardado automático, datos existentes, esquema y dependencias de RC6. Compilación Windows mediante el workflow ya existente.
- Validación local Linux/Qt offscreen: 151 pruebas dirigidas superadas (6 nuevas pruebas de ordenación, 43 de interfaz general, 6 de interfaz de entrenamiento y 96 de las restantes baterías de bibliotecas, temas, progreso, enunciados, entrenamiento, cronómetro, plan y modelos). La compilación Windows y la prueba real en el equipo del usuario quedan pendientes.
- Indexación: MiniLM local ONNX analiza fragmentos solapados del temario en CPU, lote de 16 y hasta 4 hilos de inferencia. Las representaciones de fragmentos se conservan en semantic-v8-cache.sqlite3; al añadir o editar temas cambia la huella de la biblioteca y pueden revalidarse vínculos de simulacros existentes. Ordenar las listas no invalida este proceso. No se han modificado el modelo ni sus criterios de clasificación.
- Actualización: desde RC6, sustituir todos los archivos del ZIP de actualización respetando carpetas. De partir de otra revisión, utilizar el proyecto completo. No borrar la carpeta de datos locales.

---

# Ágora v0.10.5 — BLOCK 09 RC6 (pendiente de validación Windows)

## BLOCK 09 RC6 — lector por geometría y cronómetro de entrenamiento
- Base RC5 íntegra; plan de estudio sin cambios. No se modifican las dependencias, la compilación, la base de datos existente ni las respuestas archivadas.
- Entrenamiento: cronómetro de tiempo activo HH:MM:SS arriba a la derecha, inicio automático al generar, pausa/reanudación voluntarias y guardado transaccional del tiempo cada cinco segundos y con cada acción. Salir o cerrar guarda y suspende el cronómetro; continuar restaura el tiempo y el estado de pausa voluntaria (no cuenta el tiempo fuera del entrenamiento). Corregir congela el tiempo al pulsar antes de la confirmación; si se cancela, se retoma solo cuando estaba en marcha. El tiempo definitivo aparece en el historial y en el detalle de resultados. Los entrenamientos anteriores sin tiempo muestran «No registrado»; los antiguos en curso empiezan a contabilizar desde esta versión.
- Lector: se conserva el camino probado de RC5 y se añade recuperación por geometría real de cuatro cabeceras a escala y ángulo variables, compensación local de iluminación e identificación de bandas de reservas sin altura fija. Las posiciones se verifican de nuevo con las secuencias completas de la rejilla. Cuatro orientaciones posibles; una contradicción de OCR ya no impide comprobar otra orientación. Para las nuevas normalizaciones se emplea evidencia cromática independiente contra artefactos de compresión sobre impresión neutra y se exige contraste real de una tachadura, manteniendo las alertas de marcas dudosas. Nunca se ajusta a un nombre de foto ni a la clave de un examen; se conserva el original. Si falta evidencia, la marca queda pendiente o se rechaza la geometría, sin inventar una lectura.
- Validación local: las 13 fotos privadas anteriores se vuelven a reconocer (1005 posiciones, 900 propuestas, 105 pendientes); las propuestas coinciden con RC5, incluidos los blancos. Tres repeticiones adicionales idénticas. No se ha comprobado una clave manuscrita exhaustiva de esas fotos, ni se ha podido reproducir un fallo acumulativo. En cinco hojas nuevas generadas con claves conocidas (600 respuestas), 480 propuestas coincidentes y 120 pendientes, ninguna propuesta discrepante en esos casos; otras pruebas de reservas con márgenes y escalas distintos, tachadura y columna incompleta. 157 pruebas dirigidas de entrenamiento, lector, OCR, modelos, importación, progreso y planificador superadas durante RC6, en baterías independientes; los últimos cambios de recuperación conservan las rutas previas. No es una garantía de lectura universal ni una compilación Windows verificada. Las fotografías privadas no están incluidas.
- Actualización: desde RC5, sustituir todos los archivos del ZIP de actualización respetando carpetas. En caso de partir de otra revisión, utilizar el proyecto completo. Compilar por el workflow Windows de GitHub Actions ya existente.

---

# Ágora v0.10.4 — BLOCK 09 RC5 (pendiente de validación Windows)

## BLOCK 09 RC5 — autoguardado, selección directa y lector óptico
- Base RC4 íntegra. Planificador de estudio en pausa: no se modifican su interfaz ni sus cálculos. Las reglas RC5 siguientes sustituyen las antiguas de guardado exclusivamente manual.
- Correctores manual y automático: persistencia transaccional del simulacro conforme cambia la configuración válida, enunciados, solucionario, respuesta, lectura óptica, anulación, paso y resultado. El botón Guardar progreso permanece. Mis simulacros muestra lo guardado sin depender de pulsar ese botón. Al salir se comprueba que la última versión válida quedó escrita; en caso de error se conserva el trabajo en memoria y se avisa. Renombrar o variar penalización/nota máxima recalcula el resultado cuando corresponde sin cambiar el identificador, perder respuestas o desvincular enunciados. Un examen pendiente no se considera corregido hasta confirmar la corrección.
- Entrenamiento: la generación, cada selección y el desplazamiento de pregunta guardan la misma sesión; Continuar simulacro recupera automáticamente las sesiones en curso. Se conserva Guardar progreso.
- Soluciones guardadas: selección directa en desplegable o buscador, sin botón Usar solución. Cambiar de solución mantiene el intento, nombre personalizado, enunciados y respuestas compatibles por número ordinario o de reserva. Se confirma únicamente la pérdida de respuestas incompatibles. Quitar solución no elimina las respuestas; eliminar un simulacro o solución de biblioteca conserva sus confirmaciones explícitas.
- Lector óptico: RC4 queda como base; detección alternativa de 4×30 y 3×3 casillas que soporta desplazamientos, recortes de márgenes, perspectivas, cambios de iluminación y fotografías horizontales. Normalización local de iluminación para interpretar marcas en el color original. Se conserva la imagen original. Se revisan casos de dos marcas azules, tinta tenue y posibles anulaciones. Si la comprobación OCR contradice una geometría, se prueba una alternativa independiente y se rechaza si continúa la contradicción. La tinta indistinguible o manuscrita fuera de la casilla puede requerir revisión. No se convierte una marca roja en respuesta de la opositora. Pool nativo OpenCV acotado.
- No hay cambios en dependencias, esquema de datos ni flujo de compilación. No se borra la base existente; los originales privados usados en pruebas no se incluyen en las entregas. Cualquier respuesta que ya hubiera sido descartada por una versión anterior no se puede reconstruir sin su fuente.
- Validación: se reprodujo el rechazo de diez de las trece fotografías con RC4. RC5 recuperó las ocho hojas ordinarias (120 filas cada una) y las cinco hojas de reservas (9 filas cada una) en pruebas locales, usando la numeración física. Las propuestas individuales requieren revisión; no se ha verificado exhaustivamente una clave manuscrita de referencia. Se hicieron lecturas repetidas y comparaciones de resultados; no se reprodujo un deterioro acumulativo. Pruebas sintéticas adicionales con impresión color y monocroma (ambas con tinta azul), cuadrículas desplazadas, giro y marcas dobles. 89 pruebas dirigidas de Qt, entrenamiento y óptica superadas; posteriormente cuatro pruebas específicas de persistencia y una de cabeceras superadas. Una ejecución global previa se interrumpió por un fallo nativo del entorno durante Qt/ReportLab, después de 343 casos superados y uno omitido en módulos anteriores a UITests; no es una validación global completa. Falta compilar y validar el EXE Windows.

---

# Ágora v0.10.3 — BLOCK 09 RC4 (pendiente de validación)

## BLOCK 09 RC4 — lectura por estructura y tipografía
- Base RC3. Reproduce el rechazo de la cabecera «Respuestas simulacro 23» y lo corrige mediante variantes de encabezados y detección estructural de tablas dominantes aun con títulos desconocidos. Conserva las comprobaciones de numeración, modelos, reservas, filas incompletas y duplicados.
- Solucionarios PDF con alternativas en negrita: después de identificar enunciados y alternativas, contrasta los glifos y su peso tipográfico con el texto completo de cada alternativa. Ignora los comentarios y negritas parciales; rechaza marcas ambiguas y conserva la confirmación del usuario. No deduce la solución a partir de conocimientos ni del temario. El modo negrita se limita a PDF con texto y fuentes legibles; no interpreta negritas de imágenes ni color/subrayado como soluciones.
- Lector de soluciones compartido por biblioteca, correctores manual y automático y recepción QR. El lector de enunciados y la recuperación explícita de documentos combinados también reconocen los encabezados nuevos; la recuperación exige coincidencia con el solucionario ya guardado. No se altera el OMR ni se convierten soluciones en respuestas del usuario.
- Comprobación local con los dos PDF S23: 120 ordinarias y 9 reservas en cada uno, 129/129 letras coincidentes de forma independiente, 129 enunciados sin avisos. Siete solucionarios anteriores: 754 entradas y tachaduras idénticas a RC3; examen de 107 preguntas idéntico. Los PDF privados no se incluyen en el ZIP; se añaden 10 pruebas sintéticas RC4.
- Validación dirigida final: 64 pruebas, 61 correctas, 3 omitidas por falta de PySide6. Batería general previa al último refuerzo de modelos: 386 pruebas, 322 correctas, 64 omitidas por falta de PySide6, sin fallos; el último refuerzo está incluido en la batería dirigida final. Almacenamiento y corrección S23 verificados en base temporal, con originales byte por byte intactos. Sin dependencias nuevas. Compilación Windows y diálogos Qt pendientes.

---

# Ágora v0.10.2 — BLOCK 09 RC3 (pendiente de validación)

## BLOCK 09 RC3 — compatibilidad de importación
- Conserva RC2 completo. Amplía encabezados, separadores, celdas de número y letra en líneas consecutivas, reservas sin dos puntos y cabeceras centradas.
- Rechaza huecos, duplicados, filas incompletas y modelos distintos; no inventa respuestas.
- Admite enumeraciones de enunciados con guiones y signos habituales. Recuperación del texto nativo cuando falla la extracción de disposición PDF.
- El error muestra lector, versión y archivo.
- Pruebas dirigidas: 122 ejecutadas, 117 superadas, 5 omitidas por falta de Qt. 12 pruebas RC3 superadas. Comparación local de los siete solucionarios y un examen aportados con RC2: entradas y enunciados idénticos. No se conoce aún el PDF exacto del nuevo fallo del usuario. Windows pendiente.


Revisión acumulativa desde 08D FIX04: incluye íntegramente RC1 (nombres largos, consulta del documento original, aviso de máximo 20 archivos y Plan de estudio).
- Enunciados: se ignoran páginas realmente vacías, incluso sin /Contents, y portadas identificadas sin preguntas. Se mantienen las referencias a las páginas físicas y las preguntas partidas entre páginas. Las páginas escaneadas se intentan recuperar por OCR local, con aviso de revisión; el texto dudoso no equivale a una página vacía.
- Soluciones: cabeceras como «Simulacro 20, respuestas correctas», tablas oficiales con cabeceras institucionales, minúsculas, varias columnas y varias páginas. Se conservan las reservas con numeración independiente, las anulaciones explícitas y la comprobación de huecos y duplicados. Las tachaduras gráficas detectadas requieren confirmación del usuario. No se inventan soluciones ni se mezclan modelos.
- Validación: 182 pruebas dirigidas, 163 superadas, 19 omitidas por falta de Qt, 0 fallos. 15 nuevas pruebas de importación. Verificación adicional con 7 solucionarios reales: 754 entradas (incluidas 9 reservas y 8 anulaciones explícitas; 10 tachaduras pendientes de decisión), dos archivos idénticos entre sí. Examen real de 107 preguntas conservado al insertar una portada y páginas en blanco. La compilación Windows y las pruebas gráficas quedan pendientes. Sin dependencias nuevas.

---

# Ágora v0.10.0 — BLOCK 09 RC1 (pendiente de validación)

Base: 08D FIX04 probado inicialmente, quedan comprobaciones de usuario.
- Nombres de temas y documentos sin topes artificiales de 100/120/200 caracteres; los nombres de archivos físicos y el título impreso del modelo conservan sus límites propios.
- Mis temas: Consultar documento abre una copia idéntica en la aplicación asociada de Windows; la copia temporal no modifica el original almacenado ni sus fragmentos. Se retira Consultar texto de la interfaz.
- Importación múltiple: máximo 20 por tanda en bibliotecas, aviso explícito en PC (incluido arrastre) y QR; rechazo íntegro de lotes excesivos, sin alterar los límites menores de otros importadores ni el máximo de 100 MB.
- Plan de estudio inicial: seleccionar tema, fecha, duración y actividad Estudiar/Repasar; agenda Hoy y atrasadas, Próximas y Completadas; marcar completado, reprogramar y eliminar actividad. Repasos opcionales a 1/3/7/14/30 días desde completar estudio. Persistencia local en tabla aditiva, sin cambios de esquema de datos existentes. Sin notificaciones del sistema ni planificación automática por examen todavía.
- Validación: 113 pruebas dirigidas, 106 superadas, 7 omitidas por falta de Qt; inferencia real y EXE Windows pendientes de GitHub.

---

# Estado actual — v0.9.4 BLOCK 08D FIX04

- FIX03A compilado y probado. FIX04: recuentos en selector, configuración compacta, tema destacado en el visor, botones de perspectiva en Mi progreso y fechas locales legibles. Pendiente validar Windows. Sin cambios en QR, MiniLM, puntuación o persistencia.

---

# Estado actual — v0.9.3 BLOCK 08D FIX03A

- Corrección de compilación FIX03: verificar coherencia de archivos, proteger pruebas Qt ante diálogos bloqueados y limitar duración del workflow. Sin cambios de funcionalidad. Pendiente validación Windows.

---

# Estado actual — v0.9.2 BLOCK 08D FIX03

- FIX02 validado en compilación y observado en Windows. FIX03: guardado explícito de entrenamiento, recuperación de borradores, límites dinámicos, mejoras visuales de filtros y selector de temas. QR y Soluciones guardadas se conservan.
- Pendiente validar interfaz y compilación Windows antes de STABLE; no se modifica MiniLM ni su generalización pendiente.

---

# Estado actual — v0.9.0 BLOCK 08D FIX01

- FIX10B validado en compilación y cobertura 200/219; temas 56–59 107/107 vinculados. Precisión de asociaciones y generalización pendientes de prueba a ciegas.
- 08D FIX01: QR terminal y recuperación de conexión, renombrado Soluciones guardadas, asignación temática manual persistente y módulo Entrenamiento (generación, borradores y resultados independientes).
- Validar Windows, móvil físico y pruebas de un temario desconocido antes de declarar STABLE. No se modifican los umbrales de MiniLM ni se añade aprendizaje neuronal en esta revisión.
- Plan de estudio y siguientes mejoras pendientes.

---

# Estado actual — v0.8.9 BLOCK 08C FIX06

- FIX06: lectura del PDF real comprobada; ámbito explícito limita candidatos y contraste léxico por contenido; diagnóstico de lectura de la biblioteca y simulacros. Clasificación real de temas 56–59 y EXE Windows pendientes de validación. No avanzar a BLOCK 09 ni declarar STABLE hasta verificar los datos reales.
- FIX05: conservar la navegación y el visor por tema, que el usuario ha validado visualmente. QR sin modificaciones en FIX06.
- Los ámbitos explícitos acotan la búsqueda; no se asigna por nombre de simulacro ni se inventan explicaciones o referencias.

---

# Estado actual — v0.8.2 BLOCK 08B FIX01

- 08B: ajuste de selección directa de enunciados y revisión de rotulación incorrecta; validar en Windows. 08A y 07 siguen estables.
- 08C: vinculación con evidencia textual y opción sin coincidencia, sin inventar referencias. Excluir enunciados pendientes de revisión. No avanzar hasta validar 08B.
- Lector óptico: no se modifica, pendiente de afinar si fallan nuevas fotografías.

---

# Estado actual — v0.8.1 BLOCK 08B RC1

- 08A: validado por el usuario. 08B: enunciados, biblioteca y consulta; pendiente de validar en Windows.
- 08C: vinculación de preguntas al temario importado, con evidencia textual verificable y opción Sin coincidencia fiable; nunca inferir un tema por el nombre del simulacro ni inventar respuesta, explicación o referencia. Diferenciar solución oficial de la evidencia de estudio. Excluir enunciados pendientes de revisión de la vinculación automática.
- 08D: completar Mi progreso y Repasar respuestas por tema, con trazabilidad y actualización de vínculos.
- Entrenamiento, Plan de estudio y personalización posteriores.
- Lector óptico: no se modifica ahora; revisar fotos desconocidas que fallen tras las pruebas de usuario.

---

# Actualización 06D FIX01 — v0.6.22

Validar biblioteca externa, cantidades reales, numeración y orden multipágina, animación de secciones. Mantener 06C como estable. Siguiente 06E: integrar modelos aprendidos en el corrector tras validación de 06D.

---

# BLOCK 06D — RC1 v0.6.21 (pendiente de validación)

06C FIX01 STABLE. Nuevo aprendizaje geométrico de modelos externos en blanco. La numeración se propone por orden de bloques y se confirma explícitamente. 06E: asociar y reconocer automáticamente modelos externos/propios; registro geométrico de foto respondida contra referencia, diferencia de tinta, QR impreso y fallback al lector universal. No incluir documentos personales en el repositorio.

---

# BLOCK 06C — FIX01 v0.6.20 (pendiente de validación)
06C RC1 validado por usuario. Pulido de biblioteca, editor, PDF y eliminación selectiva de páginas. Siguiente 06D: importar modelos en blanco desde PC o QR, biblioteca y corrector; 06E integración de lectura de modelos propios/externos. Mantener compilación manual.

# BLOCK 06C — RC1 v0.6.19 (pendiente de validación)
06B FIX01 v0.6.18 validado por usuario. Nueva pantalla Mis modelos, generador, biblioteca y PDF. Ajuste visual y cierre QR. No avanzar hasta validar. Siguiente: 06D importar modelo en blanco (PC/QR), detectar geometría, conservar original y registro opcional, acceso desde corrector y biblioteca. Después 06E lectura específica de modelos propios/externos y pruebas generalistas; continuar 07, 08, 09–13. OCR de opciones y formatos desconocidos sigue pendiente. Mantener compilación manual.

# BLOCK 06B — FIX01 v0.6.18 (pendiente de validación)
QR global con envío automático y cuenta atrás de 15 minutos. Destinos actualmente disponibles: Soluciones de ambos correctores, Respuestas del automático y Mis plantillas. Extender esta misma conexión al importar temas y modelos en bloques futuros. Ocultar anotación OCR sin retirar avisos de errores. RC1 validado por el usuario en lector y pendiente de ajustar QR; FIX16 permanece punto de restauración estable. No avanzar a 06C hasta validar FIX01.

# BLOCK 06B — RC1 v0.6.17 (pendiente de validación)
FIX16 es el punto estable anterior. RC1 incorpora OCR de números y prefijo R como complemento del OMR, con verificación por secuencia y QR reutilizable. Queda mejorar OCR en reservas pequeñas, letras de opciones, formatos desconocidos y páginas parciales; preservar el lector estable. 06C Mis modelos / generador PDF, 06D modelos externos, 06E reconocimiento combinado siguen pendientes.

# Ágora — hoja de ruta acordada

Desarrollo incremental por bloques; mantener la última versión STABLE y no avanzar sin aprobación. Windows, Python/PySide6/SQLite, estética rosa pastel y blanco. Primera versión funcional del corrector: fin de BLOCK 06.

1. Interfaz, arquitectura, menú y configuración local. STABLE visual: FIX03, marca ÁGORA clásica y ocho botones 4×2.
2. Corrector manual (v0.2.0 RC1 y FIX01 validados por el usuario): número de preguntas y opciones configurables, reservas, anulaciones, blancos, puntuación configurable, plantillas guardadas y navegación rápida. No contar casillas fuera del examen como blancas.
Regla transversal de interfaz: la rueda nunca modifica desplegables cerrados ni valores numéricos; navegación directa por pasos con validación y recálculo de resultados. Guardar plantilla de respuestas = guardar solucionario y configuración, no respuestas personales; consulta de solo lectura.

3. Importador universal (RC1: PC/arrastre/QR de un PDF o DOCX; importación múltiple e imágenes pendientes): **toda** importación presente o futura ofrece ordenador (selección y arrastre) o móvil (QR, red local, selección múltiple, fotografías, progreso, sin nube). Seguridad: token temporal, límites de tamaño, validación de tipo, cerrar servidor al terminar.
4. Extracción de soluciones (RC1 integrado en el corrector manual; automático en BLOCK 06; OCR pendiente): importar obligatoriamente el solucionario PDF/Word (o reutilizar uno ya importado) en ambos correctores; nunca exigir transcribirlo. Leer texto digital, formatos compactos, columnas, documento independiente o soluciones al final del examen, numeración de reserva diferenciada y revisión editable de incidencias; OCR si necesario. Manual = introducir respuestas personales a mano; automático = importar también hoja de respuestas.
5. OMR: hoja real de 120 ordinarias + 9 reservas y A/B/C, alineación de perspectiva, marcas azules y rojas separadas, ignorar resaltado verde, advertir ambigüedades; prueba con foto original sin correcciones y con correcciones. No inferir automáticamente respuestas dudosas ni asumir que el rojo representa respuesta original.
6. Revisión visual editable de respuestas y corrección automática. Verificar contra datos manuales antes de aprobar.
7. Historial y exportación. Adelantado en BLOCK 03–04 FIX01: guardar progreso explícitamente, lista básica de simulacros en curso/finalizados, abrirlos y avisos de salida/reanudación. Pendiente organización avanzada, exportación y compatibilidad con el corrector automático cuando exista.
8. Estadísticas.
9. Biblioteca de PDF y Word, indexación de temas.
10. Extracción de enunciados, opciones y explicaciones existentes.
11. Vinculación con temario, referencias comprobables y explicación; no inventar fuentes. IA local/API a evaluar, no requerida para el corrector.
12. Banco de errores y repaso.
13. Planificación y repasos espaciados (propuesta futura).

Materiales de prueba externos: plantilla en blanco y corregida, S24 enunciados, respondido y soluciones, test de temas 56–59 y cuatro DOCX. No distribuirlos con el software. Antes de fijar penalización, confirmar fórmula exacta: no asumir que el ejemplo corregido establece una regla universal.

Norma visual: confirmaciones Sí/No en español; flechas y listas de controles acordes a la estética pastel, sin cambios mediante rueda.

FIX01 de BLOCK 03–04: importación en dos tarjetas con iconos y pantalla QR separada; cancelar centrado, URL oculta, IP solo para diagnóstico, límite 100 MiB por documento. Guardado explícito de simulacros independiente del borrador automático de recuperación; aviso al salir con cambios y al volver a entrar, no borrar intentos archivados al iniciar uno nuevo. Mantener estas reglas en módulos futuros.

FIX02 de BLOCK 03–04 (v0.4.2): quitar campos redundantes de configuración; detectar ordinarias y reservas desde solucionario, confirmar opciones únicamente durante importación (la mayor letra es un mínimo). Mis simulacros permite eliminar con confirmación irreversible, incluyendo borrador vinculado si existe, sin afectar a otros intentos ni plantillas. FIX01 validado por usuario; FIX02 COMPLETO validado por el usuario en Windows. BLOCK 03–04 STABLE para corrector manual.

BLOCK 05 RC1: lector experimental de plantilla 120+9 A/B/C, sugerencias azules, recortes y revisión, ajuste manual de esquinas, PDF 1–2 páginas o JPG/PNG desde PC o móvil. No integra puntuación ni guardado de lectura hasta BLOCK 06. Artefacto de GitHub nombrado por VERSION, BLOCK, BUILD_LABEL y número/intento de ejecución.

BLOCK 05 FIX01: actualizar empaquetador y prueba de arranque del EXE real obligatoria antes de publicar; no avanzar hasta validar en Windows.


BLOCK 06 RC1: integración del lector en el mismo asistente del manual; importador único para hojas, dos archivos/páginas PC o QR por lote, máximo 100 MiB; orden indiferente por geometría de la plantilla (no OCR de números arbitrarios). Ajuste de reservas por círculos, propuestas de azul/blanco, pendientes filtrables, confirmación conjunta y puntuación. Borradores independientes y modo en historial, migración SQLite 4. Recortes no persistidos; solo letras y datos del examen. Mantener BLOCK 05/06 en validación hasta pruebas en Windows, móvil y revisión de muestra real.


BLOCK 06 FIX01 (v0.6.1): usuario confirmó nota 5,89, 74/33 y resto de flujo RC1; pendiente perfeccionar recortes. Nueva alineación por círculos de ambas páginas y ajuste por fila. Interfaz compacta, carga automática de plantillas con protección ante sustitución y consulta/eliminación conservadas, modo visible junto al nombre en historial. Pendiente validar FIX01 antes de cerrar 05–06 STABLE.


BLOCK 06 FIX02 (v0.6.2): quitar plantilla sin borrar archivo guardado; resaltar números pendientes manuales; persistir imágenes de lectura, alineación y recortes en SQLite 5 junto con respuestas confirmadas; conservar originales visuales al reabrir, no PDF binario. Ajustar por cuatro centros de círculos específicos (zoom/deshacer/reiniciar/auto), mantener lectura anterior si falla. Las fotos de versiones previas no son recuperables automáticamente. Validar antes de STABLE.


BLOCK 06 FIX03 (v0.6.3): FIX02 validado por usuario (incluido ajuste de alineación). Inicio/menú lateral de los correctores siempre crea un examen nuevo; recuperar únicamente desde Mis simulacros. Aviso al salir con cambios: Guardar y salir, Salir sin guardar (descarta cambios no archivados), Cancelar. Consulta de plantilla no modifica nombre, configuración, respuestas o intento; selección con trabajo activo no carga automáticamente, Usar plantilla explícito. Mi temario > Mis plantillas conserva documentos de soluciones originales aceptados (PDF/DOCX, deduplicados) y plantillas reutilizables; vista PDF local y exportación de copia. SQLite esquema 6, migración conservadora. Los PDF antiguos no se pueden recuperar si no se archivaron. Mis temas se implementará en BLOCK 09. Estas reglas reemplazan las antiguas de recuperación automática al entrar. Pendiente validación Windows antes de STABLE.


BLOCK 06 FIX04 (v0.6.4): FIX03 validado. Biblioteca recíproca única; importación múltiple de solucionarios PC/QR, registro automático con nombre del archivo, guardado con nombre elegido y aviso de patrones exactos. Fichas con original y plantilla, orden alfabético/cronológico y metadatos, botones grandes Mis temas/Mis plantillas, eliminar textos redundantes. SQLite 7 conserva datos y fechas desconocidas sin inventarlas. Imágenes y PDF escaneados como solucionarios pendientes de OCR específico. Temarios BLOCK 09. Pendiente validación Windows.

BLOCK 06 FIX05 (v0.6.5): raíz Mi temario con dos pantallas independientes; importación de soluciones en correctores no registra plantillas hasta guardar explícitamente; importación biblioteca confirma lectura y solicita nombre, aviso de coincidencia previo. Eliminación explícita y transaccional de plantilla y simulacros vinculados tras aviso, sin inferir vínculos por coincidencias. SQLite 8 preserva datos antiguos y evita reutilizar IDs. Pendiente validación Windows. OMR y puntuación intactos.


BLOCK 06 FIX06 (v0.6.6): FIX05 validado para plantilla inicial. Se reabre validación de OMR por hojas de otros diseños y reservas ausentes. Configuración de ordinarias y reservas con contraste contra solucionario; reservas pendientes no bloquean si el usuario confirma, advertencia si se necesitan para anuladas. Detección de bloques cuadrados con confirmación de numeración, ajuste guiado para cuadrículas regulares diferentes, opciones impresas 2–5 frente a opciones válidas, varias páginas y reservas mixtas. Centrado de tarjetas de Mi temario. Sin OCR genérico automático de números ni guardado de modelos por ahora. SQLite 8 sin nueva migración. Pendiente pruebas de Windows y hojas adicionales antes de STABLE y BLOCK 07.


Norma de compilación desde FIX06: workflow_dispatch exclusivamente, sin push. Subir todos los archivos antes de ejecutar una sola compilación manual desde Actions (main). Retención de artefactos nuevos: 3 días; conservar EXE STABLE localmente. Mantener nomenclatura de versión, pruebas unitarias y prueba de arranque. No hay cambios de código de aplicación ni de esquema de datos por este ajuste de CI.

FIX07 (v0.6.7): componente común de tarjetas centradas para Inicio, Mi temario, importación; círculos con ajuste local independiente por columnas; círculos conocidos antes de cuadrados, respaldo anterior, diálogos adaptados a la altura de pantalla. Validación de FIX06 parcial; mantener 05–06 en revisión hasta probar hojas variadas en Windows. Compilación solo manual.

FIX08 (v0.6.8): nuevo ajuste de contornos circulares por fila/columna, validación del respaldo por columna y distinción frente a cuadrados; conservar lecturas guardadas hasta reimportar/reajustar expresamente. S24 pendiente de validar con foto original en Windows.

FIX09 (v0.6.9): restablecer numeración sin reimportar; conservar orientación de fotografía de cuadrados; recortes rectificados por fila y geometría archivada compatible con lecturas antiguas. Validación Windows pendiente. Mantener BLOCK 06 hasta confirmar.

FIX10 (v0.6.10): importar NumPy en choose_numbering; mantener las pruebas y el flujo de compilación manual. Pendiente de validación Windows.

FIX11 (v0.6.11): espacio de ajuste de alineación común, restauración automática desde imagen guardada, vista previa antes de aplicar y anulaciones por intento con reservas. Pendiente validar Windows antes de STABLE.


## BLOCK 06 — FIX12 — v0.6.12
- Ajuste común para círculos y cuadrados: elegir una columna detectada, señalar los cuatro centros de esa columna, previsualizar y aplicar. Las demás columnas se conservan. Redefinir bloques reconstruye una página si la detección inicial fue incorrecta. Restablecer automática usa la imagen guardada.
- Se rechazan encuadres desproporcionados y bloques que se solapan con otras preguntas.
- Una raya roja que atraviesa la fila deja la respuesta pendiente con «Posible anulada · tachadura roja · revisar». Una cruz roja aislada sigue siendo informativa. La anulación requiere confirmación del usuario; no se modifica el motor de notas.
- Las cuatro pruebas de regresión añadidas pasan localmente. La prueba gráfica común queda pendiente de GitHub.


# ÁGORA v0.6.13 — BLOCK 06 — FIX13

- Círculos, cuadrados y diseños regulares alternativos: una ruta automática común tanto al importar como al restablecer. Los cuadrados ya no abren el diálogo de numeración. Si no se reconoce la hoja con suficiente seguridad, se ofrece la misma ventana de ajuste (sin seleccionar previamente el tipo de plantilla), conservando la imagen mientras se ajusta.
- Numeración automática por orden de columnas en hojas regulares completas, usando la configuración del examen; se ignoran casillas físicas sobrantes al trasladar respuestas al examen. No se presupone numeración fiable de páginas parciales o arbitrarias: ajustar manualmente si no se puede identificar. El lector no incorpora aún OCR general de numeración impresa.
- Mejora de color: canal de contraste para contornos coloreados, eliminación de tinta impresa repetida de las máscaras de marcas y distinción de rayas rojas frente a fondos rosas o magenta. Detector geométrico adicional para cuadrículas regulares sin marco y con posiciones diferentes de la plantilla conocida. La imagen original se conserva; no se promete identificar tinta indistinguible de la impresión ni diseños arbitrarios.
- Botones de ajuste compactos, texto centrado; se conserva la vista previa y aplicación explícita. No cambia el motor de puntuación, las anulaciones, las reservas, la base de datos ni el QR. No modificar windows.yml; compilación manual.
- Pruebas locales: 27 pruebas OMR anteriores + 4 nuevas + 57 de otros módulos = 88 superadas por grupos. 27 pruebas GUI pendientes en Windows. Comprobaciones adicionales con los archivos de referencia externos: plantilla rosa en blanco (120 ordinarias, 9 reservas, sin falsas anulaciones), TEST 10 (103 propuestas, 8 blancos, 1 duda en 112 preguntas) y plantilla corregida original (106 propuestas, 1 duda en 107 preguntas). Las nuevas fotografías de color que fallaron en el ordenador del usuario no están adjuntas, por lo que no se han reproducido directamente. No se distribuye material privado.



## FIX14 (v0.6.14)
Detector complementario de filas repetidas, exclusión de cabeceras, muestreo de tinta y rayas azules/rojas, renombrado de plantillas y selector QR ampliado. Pendiente validación de usuario, OCR general de numeración y mayor variedad de diseños.

FIX15: refuerzo de numeración y eliminación del ajuste geométrico manual en interfaz. BLOCK 06B: OCR local, verificación real de números. BLOCK 06C: Mis modelos y PDF personalizable. BLOCK 06D/E: importar modelos en blanco y reconocer modelos propios/aprendidos. Pendientes, no implementados en FIX15.

### Siguiente tras validación de FIX16
BLOCK 06B: OCR local y numeración universal; BLOCK 06C: Mi temario / Mis modelos y generador PDF personalizable; BLOCK 06D: importar modelos externos en blanco por PC/QR y aprender geometría; BLOCK 06E: identificación automática de modelos propios y aprendidos. El lector universal sigue admitiendo modelos externos sin registro previo.

v0.6.25 (06D FIX04): refinamiento visual del predictor, selector QR nativo único y fallback OCR de solucionarios en columnas con reservas. No se altera el motor OMR, la biblioteca ni el sistema de anulaciones. Próximo bloque tras validación: 06E, integrar modelos propios y aprendidos con lector.

v0.6.26 (06D FIX05): corregida omisión de letra durante OCR de columnas observada en Windows; pruebas de regresión sin alterar el flujo ni el motor OMR. 06E queda pendiente hasta validar FIX05.

### BLOCK 06D FIX06 · v0.6.27
Corrección del OCR de solucionarios tras compilación 95. Recuperación de número, letra y fila omitidos con lectura física independiente. No se adelanta 06E. Cerrar 06D únicamente tras compilar y validar la foto del simulacro 19 en Windows.

### BLOCK 06E · v0.6.28 RC1
06D FIX06 (v0.6.27) confirmado por el usuario. Integrar reconocimiento por QR de identificación de modelos propios, geometría exacta y marcas negras, reconocimiento visual de modelos en blanco aprendidos, separación de tinta/impresión y fallback universal. Se conserva lectura automática sin seleccionar modelos manualmente; nombre visible al consultar hoja. Pruebas de modelos predefinidos, personalizados, reservas, perspectiva, ambigüedad, persistencia y smoke EXE. Pendiente validación Windows y hojas físicas antes de declarar 06E STABLE. Tras ello seguir con el siguiente módulo acordado, sin reabrir innecesariamente OMR.


## Ágora v0.7.0 · BLOCK 07 RC1
Base v0.6.28: usuario confirma 10/12 comprobaciones, pendientes solo dos pruebas físicas de modelos impresos. Mi progreso usa simulacros finalizados y guardados, con notas normalizadas sobre 10, fecha de último guardado, media, extremos, diferencia última/primera, agrupación semanal/mensual, distribución de respuestas evaluables y filtros. Las seis tarjetas de ambos correctores abren listas de solo lectura; se mantiene el detalle anterior y sus funciones de edición. Repasar respuestas consulta únicamente resultados guardados finalizados, sin editar ni duplicar simulacros. Ver en temario queda deshabilitado hasta importar y vincular enunciados y temas. Buscadores en historial, repaso, progreso, plantillas y modelos (Mis temas todavía pendiente). No se modifica el lector, la puntuación, el QR, el almacenamiento ni el flujo manual de GitHub. Validación gráfica y EXE pendientes en Windows; no se declara STABLE.

## BLOCK 07 RC2 · v0.7.1 — progreso por tema
Añadir perspectiva Por tema sin sustituir Por simulacro; mantener el detalle de preguntas y Repasar respuestas. Registrar relaciones confirmadas pregunta (ID de simulacro + número ordinario/R) → identificador de tema estable y referencia. Contabilizar cada aparición y conservar el simulacro de origen, no deducir por nombre, excluir preguntas anuladas y reservas no utilizadas de los indicadores evaluables. Mostrar cobertura sin tema, búsqueda y progreso por porcentaje de aciertos; la nota del examen queda intacta. En el siguiente bloque importar enunciados y temas, vincular cada pregunta individualmente con evidencia y permitir revisar asociaciones dudosas, actualizar las relaciones por Storage.replace_topic_links, abrir fuente/página y proporcionar explicación contrastada. La vista ya existe pero estará vacía con los datos actuales; no se inventan enlaces. Mantener RC hasta validación Windows y pruebas físicas 06E pendientes.

# BLOCK 08A RC1 — v0.8.0
BLOCK 07 v0.7.1 STABLE según validación 30/30. Biblioteca de temas, originales y texto con referencias. Siguiente: 08B importación de enunciados y asociación con simulacros; 08C vinculación verificada a temas y referencias, explicación y progreso por tema. Pendiente OCR de temario escaneado y reevaluar lector de respuestas con fotos nuevas más adelante. Mantener compilación manual.

## BLOCK 08B FIX01 — v0.8.2 STABLE
Validado 17/17 en Windows. Selección automática y revisión de erratas. Pendiente afinar OMR con fotografías nuevas, a petición del usuario después de completar las funciones principales.

## BLOCK 08C RC1 — v0.8.3
Vinculación léxica local y trazable por pregunta; coincidencias fuertes, propuestas revisables y sin coincidencia suficiente. Asignación y rechazo manual persistentes, reindexación de nuevos temas, progreso real por tema, repaso por simulacro intacto y por temas mediante desplegables independientes, buscador, filtro, recuentos, renombrado y procedencia por intento. No se generan explicaciones ni se garantiza comprensión semántica. Validar precisión y cobertura con más casos reales antes de declarar STABLE; priorizar precisión sobre asignación forzada. 08D: refinar recuperación semántica local, explicaciones fundamentadas y preguntas repetidas; 09 Entrenamiento; 10 Plan de estudio; personalización y revisión final del lector óptico. Compilación manual y sin material privado.


## BLOCK 08C FIX01 — v0.8.4
Alineación de desplegables. Recuperación explícita de enunciados de originales combinados archivados, con comprobación de numeración y plantilla oficial exacta. Clasificación por contraste de contenido global y búsqueda de referencias reales con contexto. Evaluar en Windows el ejercicio de temas 56–59 y la pertinencia de referencias; no declarar STABLE hasta validar. Pendiente aumentar comprensión semántica y explicación fundamentada en 08D, sin inventar fuentes, y mantener revisión óptica para el final.


## BLOCK 08C FIX03 — v0.8.6
Decisión del usuario: aplazar búsqueda inteligente y retirar búsqueda textual/semántica automática; continuar con repaso directo de preguntas. Visor común por categoría, colores y navegación, sin tabla intermedia. Mantener asociaciones manuales anteriores; ocultar automáticas sin borrar datos. Conservar biblioteca, OCR/OMR, QR, puntuación, recuperación explícita de enunciados y compilación manual. Siguiente tras validación: entrenamiento y plan de estudio según nuevo alcance; vinculación inteligente solo si se retoma más adelante.


## BLOCK 08C FIX04 — v0.8.7
FIX03 validado salvo la supresión no deseada de clasificación temática y el estado móvil. Restaurar clasificación local por tema, sin referencias ni explicaciones, con estadísticas y repaso transversal. QR: espera independiente y sesión de 15 minutos desde conexión, estado lateral y desconexión. Pendiente validación Windows y móvil. Próximos bloques: Entrenamiento, Plan de estudio, personalización y revisión OMR.


## BLOCK 08C FIX05 — v0.8.8
FIX04 validado parcialmente; clasificación 56–59 y scroll fallan según el usuario. Añadir expansión local animada, Ver preguntas por tema con visor secuencial compartido, recuperación léxica de casos dudosos, recuento de cobertura, advertencias de texto pendiente y corrección de carrera QR. Mantener datos, filtros, consulta individual, sin explicaciones ni referencias de solución. Validación real 56–59 y Qt/Windows pendiente; no avanzar a BLOCK 09 ni marcar STABLE.

## BLOCK 08C FIX07 — v0.8.10
FIX06: usuario subsana asociación/nombre erróneo de simulacro; quedan 23 preguntas sin tema entre dos simulacros, una del ejercicio 56–59. Mejora genérica de recuperación local de evidencia, contraste por pasajes/párrafos contiguos y OCR de temario impreso, tratamiento de anotaciones separadas y marcas de color, recuperación de archivos existentes con Actualizar temas. Sin E5, sin API, sin explicaciones ni referencias de respuesta. Validar clasificación, no solo cobertura, en varias oposiciones; evitar forzar enlaces dudosos. Mantener BLOCK 08C en validación.

## BLOCK 08C FIX08 — v0.8.11
FIX07: 22 preguntas sin tema, una recuperada. Se añade motor neuronal multilingüe MiniLM local como recuperación de casos no vinculados, índice incremental de vectores, diagnóstico del motor, actualización que invalida caché en memoria y progreso visible durante indexación. Descarga y prueba de inferencia durante GitHub Actions y smoke del EXE. Sin E5 ni explicaciones. Validación comercial pendiente de precisión y rendimiento reales.

### FIX09 — v0.8.12 (en validación)
Recuperación centrada en la solución oficial, contraste semántico independiente y diagnóstico persistente. No avanzar a BLOCK 09 hasta validar cobertura y precisión temática con temarios reales diversos. No forzar asignaciones ambiguas.

## v0.8.13 — BLOCK 08C FIX09A (corrección de compilación)

La compilación 111 del FIX09 se detuvo porque Chocolatey no encontró el paquete fijado de Tesseract. El workflow descarga ahora directamente el instalador Windows de la publicación de Tesseract en GitHub, con tres intentos y una versión de respaldo (5.5.0.20241111). Ambos instaladores se verifican por SHA-256 antes de ejecutar; una discrepancia cancela la compilación. Los valores publicados se consultaron en https://community.chocolatey.org/packages/tesseract y https://community.chocolatey.org/packages/tesseract/5.5.0.20241111. Se verifica la disponibilidad de spa y eng y se mantienen las pruebas previas de OCR, inferencia real y EXE. No cambia la clasificación, el diagnóstico, el modelo, la UI ni los datos del FIX09. Validación local estática; instalación y compilación Windows pendientes de GitHub.

## v0.8.14 — BLOCK 08C FIX10 (pendiente de validación)
- Contrastar solución literal exclusiva y contexto semántico sin exigir similitud elevada entre una palabra aislada y un párrafo completo.
- Detectar evidencias textuales compartidas y no resolver empates arbitrariamente; recuperar únicamente coincidencias independientes suficientemente distintivas.
- Incorporar «Volver arriba» fijo en el menú lateral de los módulos.
- Validar con los dos simulacros reales (20 pendientes en FIX09A), la navegación y el diagnóstico; mantener BLOCK 08C abierto hasta validar cobertura y precisión.

## v0.8.15 — BLOCK 08C FIX10A (pendiente de validación)
- Refinar la visibilidad de «Volver arriba»: oculto en la parte superior, visible solo al existir desplazamiento efectivo de la pantalla o de una lista interior visible. Mantener el resto de FIX10 sin cambios.


## v0.8.16 — BLOCK 08C FIX10B

Corrección de infraestructura de prueba sobre FIX10A. Pendiente de validar en Windows la prueba de scroll y las mejoras funcionales de FIX10. No avanzar de bloque.
