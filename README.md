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

# Ágora v0.9.4 — BLOCK 08D — FIX04

Base v0.9.3 FIX03A compilada y probada por el usuario. Revisión visual sin cambios en clasificación, puntuación, QR ni almacenamiento.

- Selector de temas: recuento de preguntas únicas disponibles para cada tema, según alternativas y filtros de resultado activos, incluido cero. Total seleccionado; General incluye también preguntas sin tema vinculado.
- Configuración: campos numéricos de 130 px, «máx.» adyacente, selectores y botón de generación compactos. Resumen de temas seleccionados centrado y en negrita, con nombres completos.
- Visor de entrenamiento: banda temática centrada de 19 px y negrita, se actualiza al navegar.
- Mi progreso: botones exclusivos Por simulacro / Por temas encima de los filtros de cada vista. La agrupación temporal de la gráfica sigue disponible en la vista por simulacro.
- Historial y Continuar simulacro: fecha DD/MM/AAAA · HH:MM en hora local del PC, sin alterar los timestamps guardados.
- Sin dependencias nuevas. Workflow de FIX03A intacto; huellas de coherencia actualizadas. Validación Qt/Windows pendiente.

---

# Ágora v0.9.3 — BLOCK 08D — FIX03A

Corrección de compilación sobre FIX03. Sin cambios funcionales salvo versión. El registro de compilación 117 sugiere pruebas FIX02 mezcladas con código FIX03; no se dispone del traceback completo. Subir también tests, scripts y `.github/workflows/windows.yml`, respetando rutas. El workflow verifica los seis archivos críticos de Entrenamiento antes de instalar dependencias, ejecuta toda la suite con trazas ante bloqueos y un límite de 15 minutos para las pruebas (30 para el job). Las pruebas de selector y diálogos se refuerzan; ninguna se elimina. Para futuras revisiones actualizar las huellas de scripts/run_tests.py cuando cambien los archivos comprobados. Qt y EXE pendientes de validación Windows.

---

# Ágora v0.9.2 — BLOCK 08D — FIX03

Base v0.9.1 FIX02. QR y Soluciones guardadas validados previamente. Copiar `%LOCALAPPDATA%\Agora` con la aplicación cerrada antes de actualizar.

- Entrenamiento: tercera tarjeta Continuar simulacro únicamente si existe un entrenamiento en curso guardado. Permite abrir o eliminar borradores guardados. Se conservan los borradores creados por versiones anteriores.
- Guardar progreso explícito: generar, responder y navegar ya no escriben borradores en disco. Volver, cambiar de módulo o cerrar con cambios pendientes ofrece Guardar y salir, Salir sin guardar o Cancelar. Descartar conserva la última copia explícitamente guardada; un examen nunca guardado desaparece. Corregir guarda el resultado final tras confirmar, como antes. Los errores de guardado no descartan el trabajo.
- Configuración: el número ordinario comienza en el máximo disponible (hasta 500), reservas en cero. Los filtros y ámbito recalculan ese máximo; las reservas consumen el mismo banco y dejan al menos una ordinaria (hasta 100 reservas). Introducir un número fuera de rango activa el aviso de intervalo. Si no hay preguntas, Generar muestra aviso. Se eliminan las notas técnicas inferiores; filtros compactos con estado visible.
- Selector de temas: tarjetas de ancho completo, marca de selección, títulos largos con ajuste de línea, búsqueda y selección múltiple conservadas, sin desplazamiento horizontal.
- Sin cambios en QR, OCR, MiniLM, asociaciones temáticas, puntuación, esquema SQLite o workflow. Validar visualmente en Windows, especialmente diálogo de guardado y límites.

---

# Ágora v0.9.1 — BLOCK 08D — FIX02

Base v0.9.0 FIX01; QR y nueva denominación de soluciones validados por el usuario. Copiar `%LOCALAPPDATA%\Agora` con la aplicación cerrada antes de actualizar.

- Entrenamiento: dos tarjetas con iconos de la misma clase que Mi temario, nombre del simulacro al principio, filtros de resultados combinables con botones seleccionables.
- Ámbito: selector con buscador por número/nombre, selección de varios temas conservada al cambiar búsqueda, opción General explícita. El banco se filtra por la unión de los temas elegidos; General conserva preguntas sin vínculo. No se inventan preguntas ni alternativas. Conservación de borradores y sesiones FIX01.
- Examen: botón compacto Ir a la pregunta… a la izquierda; diálogo con búsqueda por número (incluidas reservas R1, etc.). Hasta 30 preguntas totales: círculos numerados que permiten saltar directamente; por encima de 30: Ver avance con listas de números enlazados, separadas por preguntas pendientes, blancas, respondidas y anuladas. No se revela el resultado antes de corregir. Borrar selección devuelve al estado pendiente.
- Repaso de entrenamiento: el visor muestra el tema guardado con cada pregunta, o Sin tema vinculado, también al navegar entre preguntas. Se conserva el nombre del tema registrado en la copia del examen.
- Sin cambios en QR, OCR, MiniLM, clasificación, puntuación, esquema SQLite o workflow de GitHub. No se instalan dependencias nuevas.

Validar en Windows: tarjetas de acceso, nombre guardado, selección múltiple con búsquedas sucesivas, combinación de filtros, círculos y navegación para 20 preguntas, avance para más de 30 con reservas, distinción blanco/pendiente, tema visible en el repaso, conservación de datos y de sesiones anteriores.

---

# Ágora v0.9.0 — BLOCK 08D — FIX01

Primera revisión de Entrenamiento, basada en v0.8.16 BLOCK 08C FIX10B (compilado por el usuario). Pendiente de validación Windows y móvil. Copiar `%LOCALAPPDATA%\Agora` con la aplicación cerrada antes de actualizar.

## Cambios
- QR: consulta de estado sin caché con identificador de petición; al desconectar o caducar se detiene el reloj y se muestra el mensaje correspondiente. Ante pérdida de comunicación, deja de simular la cuenta atrás, deshabilita los envíos y vuelve a comprobar al recuperar conexión o foco. No se altera el límite de sesión ni la protección del servidor.
- Soluciones guardadas: nuevo nombre de la antigua biblioteca de plantillas de soluciones y sus acciones, avisos y destinos QR. No cambian los nombres de documentos existentes ni las tablas de SQLite. Los modelos y hojas físicas de respuestas siguen siendo independientes.
- Repasar respuestas → Por temas: Asignar tema / Cambiar tema en la tabla y en el visor. Se selecciona un tema existente; el vínculo manual se conserva al actualizar las asociaciones automáticas. No se inventan referencias ni se modifica la corrección. El clasificador automático MiniLM de FIX10B permanece intacto.
- Entrenamiento → Realizar simulacro: genera una selección aleatoria de preguntas originales de simulacros corregidos con enunciados legibles y solución oficial válida. General combina los temas disponibles (incluidas las preguntas sin tema); Por tema utiliza las preguntas vinculadas a ese tema. Configuración de preguntas ordinarias, reservas, 2–5 alternativas exactas y penalización, nombre opcional, filtros combinables de aciertos, errores y blancos. Se usa el último resultado original de cada pregunta literal; no se repiten preguntas idénticas ni se incluyen preguntas con soluciones oficiales contradictorias. Si faltan preguntas, informa del número disponible y no genera contenido nuevo. Se conserva el orden original de alternativas. Se distribuye la selección entre temas o simulacros cuando es posible.
- Entrenamiento: permite contestar, dejar en blanco, anular, navegar y corregir usando el motor existente de puntuación y reservas. Guarda borradores y resultados en una tabla SQLite aditiva independiente; conserva una copia de enunciado, alternativas, solución y procedencia, incluso si se elimina el simulacro original. Los resultados no modifican Mis simulacros ni Mi progreso original. Repasar respuestas dentro de Entrenamiento reutiliza el visor de aciertos, errores y blancos.
- Sin dependencias nuevas. Workflow de Windows intacto. No necesita internet en ejecución.

## Validación
1. Compilar y comprobar versión 0.9.0, conservación de datos y Soluciones guardadas en los dos correctores y biblioteca.
2. Escanear QR, enviar varios archivos, desconectar desde PC y verificar mensaje en Safari. Repetir y dejar caducar; comprobar que no permite enviar después. Probar pérdida temporal de Wi-Fi y recuperación.
3. Asignar una pregunta sin tema y cambiar otra ya asignada; actualizar temas y reiniciar, comprobar que siguen vinculadas y sus notas no cambian.
4. Generar General y por tema, probar filtros combinados, alternativas y reservas; probar solicitud superior al banco. Responder, cerrar y reabrir borrador, corregir, abrir métricas y repasar respuestas. Comprobar que los simulacros y estadísticas originales no se alteran.
5. Probar temario y examen desconocidos por el desarrollador. Mantener el clasificador actual como referencia; no se certifica precisión universal.

---

# Ágora v0.8.9 — BLOCK 08C — FIX06

Revisión sobre FIX05; pendiente de validación Windows. Proyecto completo para sustituir los archivos del repositorio y lanzar manualmente **Compilar Agora Windows** en GitHub Actions. Hacer copia de `%LOCALAPPDATA%\Agora` con la aplicación cerrada antes de actualizar.

## Cambios de FIX06
- El clasificador reconoce ámbitos explícitos en el título del simulacro (por ejemplo, `23/24/25/37`) y en el encabezado o nombre del archivo de enunciados (`Temas 56-59`, `Temas 56, 57, 58 y 59`). No asigna preguntas por el número, el orden ni el título: cada asignación requiere evidencia textual del tema candidato. Sin un ámbito explícito se compara con el temario completo. Los vínculos automáticos fuera del ámbito se recalculan; los manuales y exclusiones se conservan. Si falta un tema, no tiene texto, hay numeración duplicada o el título contradice el documento, se suspende la asignación automática de ese simulacro hasta resolverlo. No se fuerza la clasificación de las dudas.
- Contraste léxico dentro del ámbito, títulos corroborados por el texto, mejor manejo de siglas y preguntas negativas. Los distractores tienen peso limitado, y para una pregunta negativa predomina el sujeto del enunciado sobre la alternativa oficial que puede nombrar un trastorno distinto. No se cambia el solucionario ni se usa IA generativa.
- **Repasar respuestas → Por temas → Diagnóstico de lectura**: texto disponible por tema (fragmentos, caracteres, estado), enunciados y soluciones guardadas por simulacro, ámbito detectado, incidencias de numeración/texto/documento, distribución de vínculos y causas de preguntas sin vincular. Se puede copiar el diagnóstico. No muestra explicaciones ni referencias de las soluciones. Si faltan enunciados asociados, se conserva la función explícita de recuperación de solucionarios.
- El lector del temario todavía trabaja con el texto extraíble del PDF/Word; no se ha incorporado OCR de temarios escaneados. Revisar Mi temario → Consultar texto si aparecen archivos sin texto o parciales.
- Nueva firma de clasificación: recalcula asociaciones anteriores sin alterar documentos, simulacros, notas, vínculos manuales ni exclusiones. No hay migración de SQLite ni nuevas dependencias. Se conservan el visor, los desplegables y el QR de FIX05.

## Validación de FIX06
1. Compilar y comprobar v0.8.9, persistencia de documentos y simulacros.
2. Ir a Repasar respuestas → Por temas → Actualizar temas → Diagnóstico de lectura. Comprobar los temas 56–59 y el simulacro 23/24/25/37. Si el ámbito se bloquea, resolver la incidencia indicada (por ejemplo, numeración o enunciados ausentes) y actualizar.
3. Verificar las preguntas del examen 56–59 una por una frente a sus documentos originales; comprobar especialmente que una pregunta negativa no queda asignada por el tema de una alternativa errónea. Un tema fuera del ámbito no se asigna automáticamente.
4. Confirmar que se conservan Ver preguntas, navegación, animación y posición del scroll, estadísticas y QR.

Prueba local con el PDF privado real: 107 enunciados, 321 alternativas y 107 respuestas oficiales coinciden individualmente con la extracción independiente del texto del PDF; cero diferencias; ámbito 56–59 reconocido. No se dispone de los cuatro documentos reales del temario ni de la base de datos del usuario; no se certifica el porcentaje de clasificación del ejercicio. No se incluye el PDF privado en el ZIP. Validación del EXE Windows y Qt pendiente.

---

## Historial anterior

# Ágora v0.8.8 — BLOCK 08C — FIX05

Revisión sobre FIX04, todavía en validación. ZIP completo para sustituir los archivos del repositorio y lanzar manualmente **Compilar Agora Windows** en GitHub Actions. No requiere instalar Python en el ordenador del usuario. Mantener el directorio `.github` y todos los archivos de este paquete. Hacer copia de `%LOCALAPPDATA%\Agora` con la aplicación cerrada antes de actualizar.

## Cambios
- En Repasar respuestas → Por temas, cada sección se expande o contrae en el mismo lugar, con animación de 280 ms. Abrir una sección no vuelve a construir toda la lista ni lanza el clasificador. Se conservan las demás secciones abiertas. La tabla se crea al abrir por primera vez.
- Botón **Ver preguntas** al principio de la sección desplegada. Reutiliza el visor existente con Anterior, Siguiente, contador y Volver, desde la primera pregunta de ese tema. Los botones individuales siguen abriendo la pregunta seleccionada dentro de la misma secuencia. Se conserva el orden anterior (simulacros recientes primero, preguntas en orden de corrección), el filtro de resultados activo y los colores. No modifica respuestas ni notas.
- Clasificación local: conserva la búsqueda anterior y añade una segunda comparación de raíces léxicas, expresiones y contraste entre documentos para recuperar casos dudosos. Corrige cortes de palabras por guiones de PDF y exige evidencia del enunciado o respuesta oficial; no acepta coincidencias basadas exclusivamente en distractores. Una solución cuya letra no existe entre las opciones no se clasifica. Las coincidencias no concluyentes siguen sin tema. No es un modelo generativo, no aprende automáticamente ni certifica exactitud de las soluciones.
- Nueva firma del clasificador: recalcula asociaciones automáticas existentes sin borrar documentos, notas, vínculos manuales ni exclusiones. Se muestra el recuento de preguntas evaluables vinculadas y sin tema; se avisa de temas con texto parcial o pendiente. El contenido original de los documentos se conserva. No se guardan referencias de soluciones ni se generan explicaciones.
- QR: se corrige una carrera entre la respuesta HTTP y la liberación del estado de recepción. No se modifican la duración, conexión, desconexión ni presentación.
- No se cambia el esquema SQLite ni se añaden dependencias. El workflow de compilación y los demás módulos se conservan.

## Validación pendiente
1. Abrir el nuevo EXE y comprobar v0.8.8 y datos anteriores.
2. Abrir Repasar respuestas → Por temas → Actualizar temas. Comprobar el recuento y los temas 56–59 contra los documentos reales, pregunta a pregunta. La muestra privada de FIX04 no viene en el ZIP; FIX05 no se ha probado con esos documentos.
3. Desplegar un tema a mitad de lista: comprobar que no salta al final y que otros desplegados siguen abiertos. Pulsar Ver preguntas, avanzar/retroceder, volver al listado y abrir una pregunta individual. Probar filtros y diferentes simulacros.
4. Revisar Mi progreso, incorporación de nuevos temas y QR (envíos sucesivos, cambiar destino, desconectar, nuevo QR).
5. No declarar STABLE hasta validar el EXE Windows y los documentos reales.

---

## Historial de revisiones anteriores

# Ágora v0.8.7 — BLOCK 08C — FIX04

- FIX03 validado por el usuario. Se recupera exclusivamente la clasificación temática local del FIX01 (sin E5, ONNX, explicaciones ni referencias de respuesta). La aplicación guarda el tema de cada pregunta, no el pasaje encontrado. Se mantienen los vínculos manuales, las exclusiones y la consulta directa. Los vínculos automáticos antiguos se recalculan.
- Repasar respuestas y Mi progreso por temas actualizan automáticamente al entrar; «Actualizar temas» fuerza el recálculo. Los simulacros deben disponer de sus enunciados correctos. Si contienen numeración ajena al simulacro no se asignan por coincidencia de prefijo. Las preguntas ambiguas o no reconocidas quedan sin tema. No se modifican respuestas ni notas.
- QR persistente: localizar la conexión principal recorriendo la jerarquía de ventanas, mostrar estado y desconexión tanto en el lateral como en el diálogo QR. El primer sondeo HTTP de la página móvil inicia los 15 minutos. El QR sin conectar caduca tras 15 minutos de espera independiente; cambiar de destino no reinicia la sesión. Desconectar cancela cargas posteriores.
- No se añaden dependencias. Se conserva el lector óptico, la puntuación, la compilación manual y el visor directo. Copia de seguridad de datos antes de actualizar. Pendiente validación Qt/Windows y teléfono real.
- Prueba local con los cuatro Word y el PDF real de temas 56–59: 103/107 clasificadas (26, 25, 26, 26), cuatro sin tema; cobertura, no precisión certificada. No se incluyen documentos privados.

---

# Ágora v0.8.6 — BLOCK 08C — FIX03 (repaso directo)

A petición del usuario, se aplaza la vinculación automática con el temario. Se retiran tanto la búsqueda textual de preguntas como E5, ONNX Runtime, tokenizers, descarga del modelo y su prueba de inferencia. Se restaura el flujo de compilación con OCR únicamente; el nuevo windows.yml elimina en su copia de trabajo los archivos obsoletos que puedan quedar en GitHub tras una subida por sustitución. Es imprescindible actualizar `.github/workflows/windows.yml`, `requirements.txt`, `main.py` y `scripts/check_exe.py`, además de los módulos y pruebas nuevos.

## Repaso directo
- Las seis tarjetas de ambos correctores y del resumen de los simulacros abren directamente un visor de preguntas, sin tabla intermedia. También en Mi progreso, desde la comparativa y las tres tarjetas de distribución filtrada. Los desplegables de repaso por tema conservan el acceso por pregunta y permiten navegar por el conjunto visible.
- Anterior y Siguiente arriba a la derecha, contador centrado, Volver compacto centrado. Se conserva número original, simulacro, categoría, página/párrafo, solución oficial y respuesta propia. Correcta verde y negrita con ✓; respuesta errónea roja con ✗; blancos solo correcta. Anuladas y letras impresas ambiguas no reciben marcas engañosas. Se informa si no hay enunciado; nunca se genera contenido. Las listas vacías muestran 0/0. Las reservas siguen las reglas de puntuación anteriores.
- Se conserva el desplegable Detalle de preguntas de los correctores, las notas, imágenes, QR, biblioteca de temas y enunciados. La recuperación de enunciados de documentos combinados archivados permanece disponible y exige igualdad exacta del solucionario. No busca en el temario.
- Se mantienen las vistas por temas para asociaciones manuales anteriores, sin sugerencias ni nueva asignación desde el visor. Los vínculos automáticos existentes quedan excluidos de las consultas y estadísticas sin borrar sus registros SQLite. No se eliminan documentos ni cachés del usuario. La biblioteca y búsqueda normal por nombre/texto de documentos siguen operativas.
- Compilación manual. Hacer copia de `%LOCALAPPDATA%\Agora` con la aplicación cerrada. La base conserva la versión de esquema 8 y sus tablas. No se incluye material privado.

El historial inferior describe revisiones anteriores, no funciones activas de esta versión.

---

# Ágora v0.8.4 — BLOCK 08C — FIX01

Sobre v0.8.3 RC1: el usuario confirma las funciones de interfaz, pero el ejercicio de temas 56–59 muestra 107 respuestas sin tema. Se alinea a la izquierda el encabezado de cada desplegable. La búsqueda incorpora contraste de términos y secuencias de palabras en el conjunto de cada documento, normalización ligera de plurales, contexto de alternativas y referencias de párrafos cercanos. Se separa explícitamente clasificación temática de coincidencia textual; no se generan explicaciones ni se verifica la solución oficial. Se mantiene la revisión de casos ambiguos y las exclusiones manuales. Se invalida la firma del índice anterior para reevaluar automáticamente. No se usa el título del examen para clasificar.

En Repasar respuestas → Por temas, si hay simulacros antiguos sin enunciados, aparece un aviso y el botón «Recuperar enunciados de los solucionarios». Tras confirmar, solo se recuperan desde el original archivado que contiene ambos, cuando coinciden exactamente numeración, ordinarias/reservas y todas las letras del solucionario. No se modifica la puntuación, fecha, respuestas, archivo original ni enunciados ya asociados. Si no es posible, abrir Mis simulacros, añadir manualmente Enunciados (paso 2) y guardar. Volver a buscar en temario recalcula las asociaciones automáticas.

Evaluación privada con el PDF de 107 preguntas de los temas 56–59 y sus cuatro Word: RC1 12 asociaciones; FIX01 103 (10 coincidencias textuales fuertes y 93 clasificaciones temáticas), 3 propuestas y 1 sin coincidencia suficiente. Distribución: 26/25/26/26, cuatro sin vincular. Con los 56 Word cargados simultáneamente: 95 asociaciones, todas a esos cuatro documentos. Primeras 25 preguntas del S24 con solo estos cuatro Word: ninguna asociación automática. Son medidas de cobertura, no certificación de precisión ni demostración de las soluciones. El caso real se probó también desde un simulacro antiguo con solo el documento original de soluciones, conservando fecha y resultado. No hay documentos privados en el ZIP. No se modifican OCR/OMR, QR, puntuación, importadores ni compilación manual. Qt y EXE pendientes de validar en Windows.

---

# Ágora v0.8.3 — BLOCK 08C — RC1

Base: v0.8.2 BLOCK 08B FIX01 validada en Windows (17/17). Compilar manualmente como siempre. Antes de actualizar, hacer una copia de la carpeta de datos `%LOCALAPPDATA%\Agora` con la aplicación cerrada. La base SQLite conserva todos los datos y añade metadatos de vínculos y rechazos; no usar una versión anterior sobre la copia migrada para restaurar.

## Vinculación local con el temario
- Importar temas con texto seleccionable (Word/PDF) y enunciados. Corregir y guardar el simulacro. Se buscan coincidencias por pregunta con el enunciado y el texto de la solución oficial; no se usa el nombre del examen ni la respuesta del opositor para clasificar. No hay servicios externos ni modelos generativos.
- Índice invertido de términos normalizados, rareza de términos, cobertura de enunciado y alternativa correcta, secuencias de palabras y diferencia entre candidatos de distintos temas. Los fragmentos conservan páginas/párrafos originales. Las coincidencias fuertes se vinculan automáticamente; una clasificación temática fuerte no demuestra que la alternativa sea correcta. El botón Ver en temario muestra el texto original y el estado. No se generan explicaciones ni se verifica la verdad de las soluciones oficiales.
- Las propuestas dudosas no se incluyen en estadísticas hasta su confirmación. Cuando no hay información suficiente se indica; no se inventa una fuente. Las preguntas con alternativas pendientes de revisión no se vinculan automáticamente. Se puede consultar la referencia, elegir otra propuesta, buscar dentro de un tema manualmente, confirmar o quitar el vínculo. Para guardar una asociación, el simulacro debe estar guardado y su enunciado/solucionario no debe haber cambiado sin guardar.
- Al guardar un resultado o entrar en Progreso por tema / Repasar por temas, se actualizan vínculos si cambiaron documentos o solucionario. Volver a buscar en temario fuerza la evaluación de todos los intentos guardados. Las decisiones manuales se mantienen al reevaluar; un vínculo eliminado explícitamente no se restablece automáticamente para la misma fuente de preguntas. Renombrar conserva las relaciones; eliminar un tema elimina sus relaciones pero no los exámenes. Una nueva fuente de preguntas invalida los enlaces anteriores.
- Repasar respuestas: Por simulacro conserva el resumen y las seis tarjetas. Por temas: buscador, filtros, desplegables independientes, nombre editable, recuento por tema, tabla con simulacro, pregunta, resultado y acceso a la consulta. Sin tema vinculado incluye respuestas evaluables no asignadas; Mostrar propuestas de temas permite ver los candidatos sin sumarlos a las estadísticas. Cada intento cuenta una vez. Anuladas y reservas no utilizadas quedan fuera de estadísticas por tema. No se modifica la puntuación del examen ni las respuestas.
- El lector OCR/OMR, el QR, importación de enunciados y flujo manual de GitHub no se modifican. Se conserva la futura revisión de fotografías nuevas. Limitaciones: la búsqueda es léxica, no comprende todas las paráfrasis ni puede validar lógicamente una respuesta. Los temas escaneados sin texto extraído no se pueden buscar aún. La primera búsqueda puede tardar según la biblioteca; hay indicador de progreso y caché local. El porcentaje de asociaciones automáticas es conservador, no una medida de precisión.

# Ágora v0.8.2 — BLOCK 08B — FIX01

Sobre v0.8.1 RC1. Enunciados: selección directa mediante activación del desplegable o sugerencia predictiva (Enter para un único resultado); sin botón Usar. Filtrar no cambia el documento. Se conserva confirmación de sustitución, y al cancelar se recupera la selección anterior. Guardar en biblioteca refresca la lista. Revisión de alternativas mal rotuladas: se muestran los textos con sus letras impresas y sin fusionar alternativas; una acción explícita propone distribuirlos por orden, conservando el aviso hasta confirmar la revisión. Compatibilidad con instantáneas RC1 que guardaban marcadores «fuera de secuencia». Los documentos válidos mantienen su identificador. No se altera el solucionario oficial, la nota, el lector óptico, la biblioteca de temas ni el flujo QR. Vinculación 08C pendiente. Compilación manual. Suite completa: 183 correctas, 50 omitidas por falta de Qt, 0 errores.

---

# Ágora v0.8.1 — BLOCK 08B — RC1

Base: v0.8.0 08A validada. Enunciados opcionales como paso visual 2 de ambos correctores (Configuración, Enunciados, Soluciones, Respuestas, Resultado). Se conservan los IDs internos de las etapas anteriores para recuperar borradores antiguos. Importación de PDF con texto seleccionable y DOCX con numeración escrita; PC, arrastre y QR global reutilizable. Se separan preguntas, alternativas, reservas, anotaciones y listados explícitos de soluciones; revisión y edición de texto por pregunta, referencia a página/párrafo, avisos por saltos de numeración y alternativas mal rotuladas. El solucionario oficial sigue siendo la única fuente de calificación. Enunciados opcionales, pueden adjuntarse a un examen ya guardado sin cambiar nota ni respuestas. Mis enunciados: biblioteca compartida, consulta, buscador, descarga, renombrado, eliminación sin borrar las copias usadas en simulacros; guardado explícito. En resultados y Repasar respuestas se puede abrir el enunciado al pulsar su número. Mi progreso mantiene las vistas existentes. No se asignan temas automáticamente ni se generan explicaciones: BLOCK 08C pendiente. Los PDF escaneados, fotografías de enunciados y numeraciones automáticas Word no se garantizan en esta RC.

Pruebas: 86 descubiertas en módulos dirigidos, 81 correctas, 5 omitidas por ausencia de Qt, 0 fallos. Cinco PDF privados de preguntas: 645 identificadores (5×120 + 5×9), S19 pregunta 38 con rotulación A/A/B original señalada. S24 anotado comparado con original anterior: notas apartadas de alternativas en estos ejemplos; 125 coincidencias completas y cuatro diferencias textuales presentes en los documentos. 56 Word de temas con extracción de texto, 26.301 fragmentos. No se incluyen los materiales privados ni se ha reejecutado la suite óptica completa. El motor óptico, OCR de soluciones, calificación, dependencias y workflow son idénticos al 08A. Compilar manualmente con Run workflow.

---

# Ágora v0.6.22 — BLOCK 06D — FIX01

Base: 06D RC1. Corrige la colisión entre el atributo ModelsPage.window y QWidget.window(), que impedía abrir la importación y la biblioteca de modelos externos. La biblioteca usa la ventana principal real, tanto desde PC como desde el QR y el corrector. Las cantidades iniciales son orientativas: se priorizan los identificadores impresos del PDF y el OCR local en imágenes, con numeración geométrica propuesta cuando no hay evidencia suficiente. El detector descarta columnas solapadas y no guarda si la numeración impresa y la geometría discrepan. La revisión muestra todas las páginas, columnas, filas, primera y última pregunta; la selección muestra su página. Ordenar páginas permite subir/bajar y clasificar ordinarias/reservas o conservar una página mixta; renumera según el orden elegido. Se elimina el ajuste geométrico manual del aprendizaje. Los tres apartados de Mis modelos se abren y cierran con una animación de 280 ms. No se alteran el lector de exámenes, las notas, los datos anteriores, la transferencia QR ni el generador.

Límites: hasta 200 páginas por modelo (PDF multipágina), 20 archivos/100 MB por importación, 500 ordinarias y 100 reservas, 2–5 opciones por fila. Los dos últimos límites se mantienen compatibles con el corrector. La numeración no verificada exige revisión; no se garantiza cualquier diseño o foto. La integración de modelos aprendidos en corrección sigue pendiente del 06E. Mantener windows.yml y compilar mediante Run workflow manual. No instalar Python.

---

# Ágora v0.6.21 — BLOCK 06D — RC1

Base: v0.6.20 06C FIX01 validada por el usuario. Importar modelo en blanco desde Mis modelos o Corrector automático; PDF/JPG/PNG, PC, arrastre o QR global. Seleccionar número de preguntas, reservas y opciones impresas; revisar las casillas y los inicios de cada bloque, corregir o añadir bloques si hace falta, confirmar y guardar. Se conserva el original, la imagen de referencia y la geometría normalizada en external_models.sqlite3. Biblioteca con consulta, descarga, renombrado y eliminación. La lectura de hojas respondidas NO usa aún esta biblioteca: integración prevista en 06E. No se modifica el lector estable ni el flujo de compilación.

---

# Ágora v0.6.20 — BLOCK 06C — FIX01

Base: 06C RC1 v0.6.19 validado por usuario. Pulido visual y eliminación selectiva de páginas. Se conservan el solucionario, las revisiones, imágenes y respuestas de las demás páginas. Si ordinarias y reservas comparten página, se elimina solo la categoría seleccionada y se conserva la foto para la restante. Si hay varias hojas de un tipo, se permite elegir una. Guardar progreso actualiza el simulacro. La sesión QR permanece abierta. Releer conserva el tipo de preguntas de la lectura seleccionada.
- Mis modelos: miniaturas del PDF real, cuadrícula de dos columnas y botones compactos. Consulta con campos de solo lectura sin flechas, casillas deshabilitadas y color con nombre descriptivo y muestra del RGB elegido.
- PDF: observaciones sin líneas interiores, símbolo vectorial del logotipo original sin fondo, en el color de impresión legible. Sin cambios de geometría de casillas ni identificador. Los colores muy claros conservan la protección de contraste del RC1.
- No se modifica el motor OMR/OCR, la puntuación, la sesión QR, ni el esquema de almacenamiento. Compilar manualmente con el windows.yml existente. Próximo 06D después de validar este FIX.

## Histórico (06C FIX01 prevalece)

# Ágora v0.6.19 — BLOCK 06C — RC1

Base: 06B FIX01 validado por el usuario. Copia estable: conservar ZIP v0.6.18 y copia de datos.
- Mi temario > Mis modelos, tercer botón y pantalla independiente. Cuatro diseños de serie, consultables, descargables y personalizables sin modificar originales.
- Generador A4 con vista previa del PDF real, paginación, 1–500 ordinarias, 0–100 reservas, 2–5 opciones (límites del corrector), hasta cuatro columnas, círculos/cuadrados/óvalos, orientación, color, márgenes, tamaño de casillas, título, cabecera, logo, notas y reservas separadas. Si no caben, reduce columnas/pagina; no encoge las casillas. Colores demasiado claros usan tinta oscura para conservar contraste. Guardado local independiente models.sqlite3; editar, renombrar, eliminar con aviso, exportar PDF e imprimir. Se incluyen marcas de alineación e identificador QR de diseño; su lectura específica está pendiente del 06E. El modelo generado no es un solucionario. Importar modelos en blanco desde PC/QR y aprender sus geometrías: 06D, no implementado aún. No se modifica OMR/OCR ni puntuación.
- QR móvil: reloj de 48 px, sin notas redundantes. Al desconectar o agotar tiempo, la web oculta todos los controles y muestra el motivo. El servidor conserva temporalmente únicamente el estado final (hasta el plazo original + 60 s), sin admitir envíos. Si se corta Wi-Fi no puede conocer el motivo hasta reconectar; muestra error de conexión. Se mantienen importación inmediata, enrutamiento y avisos de sustitución.
- Subir todos los archivos, incluyendo requirements.txt (añade ReportLab); mantener windows.yml del 06B RC1, ejecutar Run workflow manualmente. No instalar Python. Se añade comprobación de PDF generado al smoke test del EXE. No se incluyen documentos privados.

Validación local: 146 pruebas ejecutadas, 113 correctas y 33 gráficas omitidas por falta de PySide6; comprobación adicional de los tres estados de página móvil mediante JavaScript y decodificación del QR de las dos páginas del modelo clásico. Revisadas visualmente las dos páginas del clásico y el compacto. Pendientes Windows, impresión real y Safari.

## Histórico (06C RC1 prevalece)

# Ágora v0.6.18 — BLOCK 06B — FIX01

- Sesión móvil global: el QR dura 15 minutos desde su creación, sin reiniciarse con cada envío. La ventana del PC acepta la primera tanda automáticamente; la página del móvil sigue disponible y muestra el destino y la cuenta atrás. Conservar el navegador abierto, navegar a Soluciones (manual o automático), Respuestas del automático o Mis plantillas y enviar otra tanda sin escanear. El destino debe estar disponible y no ocupado; en Inicio y otros apartados se bloquea el envío. Los envíos que cambien de destino se rechazan, sin reasignación silenciosa. Límite de 20 archivos / 100 MiB por tanda (1 archivo para Soluciones). Desconectar móvil en el lateral o cerrar Ágora finaliza la sesión. Se mantiene la revisión de solucionarios y las confirmaciones de sustitución de respuestas solapadas; no se exige confirmación de sustitución para una hoja adicional sin solapamientos. Las duplicidades en biblioteca siguen su flujo normal.
- El resumen/tooltip del OCR se oculta, pero la comprobación de numeración, los avisos importantes y el lector OMR se conservan. No se modifican las fórmulas, la base de datos ni la configuración del compilador RC1.
- Pruebas de HTTP nuevas: sesiones, cambio de destino durante la transferencia, caducidad y formatos; pruebas gráficas añadidas para enrutamiento y cancelación de sustitución. Validación Windows/iPhone pendiente. No se incluyen documentos privados.
- Compilación manual: conservar el windows.yml del RC1.

## Histórico (06B FIX01 prevalece)

# Ágora v0.6.17 — BLOCK 06B — RC1

- OCR local de numeración impresa con Tesseract, añadido como comprobación del lector OMR estable (FIX16). Extrae el área a la izquierda de cada fila, elimina marcos y agrupa caracteres. Contrasta anclas fiables de cada columna; solo remapea con evidencia consistente y rechaza numeraciones duplicadas o secuencias contradictorias repetidas. Si no hay OCR fiable conserva la numeración geométrica, identificándola como tal. No cambia detección de marcas, anulaciones, puntuación o reservas. No es todavía un lector universal ni reconoce cualquier formato, y el OCR de letras de opciones queda pendiente.
- La tabla muestra en una línea el número de identificadores contrastados directamente y por secuencia; el número de pregunta tiene un tooltip con el tipo de verificación. El archivo óptico conserva la información y admite registros antiguos.
- QR reutilizable en todas las importaciones de selección múltiple (respuestas y biblioteca). Mantiene la ventana abierta, acumula tandas, muestra archivos nuevos y total, y permite Importar archivos (N) al terminar. Cierre con confirmación si hay archivos recibidos. Límite acumulado de 20 archivos / 100 MB en las pantallas actuales; el QR caduca tras 15 minutos sin nuevas tandas (5 min para importación individual). Un solucionario individual se sigue recibiendo como antes.
- El workflow Windows cambia: instalar Tesseract en el runner, empaquetarlo y verificar la ejecución real desde el EXE. Sustituir .github/workflows/windows.yml además de todos los archivos del ZIP; continúa siendo compilación manual exclusivamente. No se requiere Python ni Tesseract en el ordenador del usuario. La compilación Windows y el diálogo Qt se validan en GitHub; no se han ejecutado en el entorno Linux sin Qt.
- Próximos pasos: validación de 06B, OCR de opciones y ampliación de formatos; BLOCK 06C Mis modelos y generador PDF; 06D modelos externos en blanco; 06E reconocimiento de modelos. No se incluyen fotografías privadas.

Validación local: suite no gráfica de 102 pruebas, 101 correctas y una carrera en el cierre QR detectada; corregida y las 6 pruebas de transferencia superadas posteriormente. 8 pruebas de OCR (incluyendo una adicional posterior) correctas con Tesseract local. En la exploración del ZIP de 20 fotos, 17 hojas ordinarias y la hoja de reservas alcanzaron OCR; dos fueron rechazadas por el detector geométrico anterior con configuración de prueba 120+9. No se puede certificar la lectura de las 20 fotos en este entorno ni la exactitud de todas las respuestas. El lector previo validado por el usuario se mantiene sin cambios de geometría. La página de reservas tiene poca evidencia OCR y conserva el reconocimiento geométrico.

## Histórico (06B RC1 prevalece)

# Ágora v0.6.16 — BLOCK 06 — FIX16

- Conserva las páginas de reserva incluso cuando el solucionario tiene cero reservas; las casillas sin solución aparecen en Reservas / Todas las preguntas y no participan en la nota. Cuando sí existe clave de reserva, se conserva el comportamiento de puntuación anterior. Importación parcial advertida explícitamente; no se descartan otras páginas válidas sin ofrecer conservarlas.
- Barra rosa bajo la tabla durante la lectura de archivos procedentes del PC o QR; procesamiento óptico en un hilo, porcentaje aproximado por etapas y páginas, tiempo estimado tras observar avance. Transferencia móvil conserva su indicador de envío. No se altera el algoritmo óptico, salvo notificaciones de progreso.
- Prueba local: página de reservas del ZIP con 112 ordinarias y 0/9 reservas configuradas: R1–R9 y recuperación de los nueve recortes en ambos casos. Prueba sintética automática de reservas y 59 pruebas no gráficas de otros módulos superadas. Suite GUI y compilación Windows pendientes; no se incluyen fotografías privadas.
- Compilación manual: no cambiar windows.yml.

## Histórico (FIX16 prevalece)

# Ágora v0.6.15 — BLOCK 06 — FIX15

- Verificación de cabeceras y secuencias de filas; detección por columnas con alturas independientes y preferencia por la foto sin deformar.
- Ajuste manual retirado de la interfaz. Releer hoja conserva la previsualización automática y las revisiones manuales.
- OCR general pendiente (BLOCK 06B).
- Validación local: archivo 2023 del ZIP, recorte sin márgenes, reducción a 650 px de ancho y perspectiva simulada: 120 filas y las ocho posibles anuladas en todos los casos. El fichero exacto recibido desde el móvil no está disponible; verificarlo en Windows. TEST10: 120 filas físicas, 103 letras, 7 blancos y 2 dudas entre las 112 configuradas; no se certifica cada respuesta. Reservas: 9 filas.

# ÁGORA v0.6.14 — BLOCK 06 — FIX14

- Lector: nuevo detector complementario de cuatro columnas de círculos (30 filas por columna) basado en contornos, contraste y continuidad, sin posiciones absolutas de las casillas. Excluye cabeceras por contraste local, reconstruye filas tachadas y valida las cuatro secuencias. Conserva los detectores anteriores y el lector de cuadrados. La numeración general por OCR sigue pendiente.
- Marcas: muestreo central adaptado al tamaño, separación de tinta de impresión repetida, detección de trazos que cruzan espacios entre casillas y de rayas manuscritas que atraviesan el hueco anterior a las opciones. Las posibles anulaciones quedan pendientes, nunca se anulan automáticamente. El ajuste manual de tres opciones comparte el muestreo.
- Mis plantillas: Renombrar conserva ID, fecha, archivo original, patrón y vínculos a los simulacros; rechaza nombres vacíos o duplicados.
- QR: selector de archivos de ancho completo, igual relleno que Enviar; logo original, nombre seleccionado y selección múltiple conservada. Sin cambios de red, límites de carga o almacenamiento.
- Validación con 20 JPEG privados: 15 hojas ordinarias de círculos, cuatro de cuadrados y una de reservas. El detector ha recuperado las 120 filas físicas de las 19 hojas ordinarias y las 9 reservas de la última. En la hoja 2023: 107 letras propuestas, 2 blancos y 11 pendientes, incluidas las ocho rayas visibles (5, 6, 24, 38, 39, 100, 108, 109). No equivale a certificar todas las respuestas: faltan claves y comprobación manual individual. Se siguen observando dudas y algunos avisos adicionales; no se promete cualquier diseño o tinta indistinguible de la impresión.
- Pruebas nuevas: renombrado, selector móvil y hoja sintética coloreada con rayas. Pruebas de regresión locales por grupos; ejecución íntegra y GUI pendientes en GitHub/Windows. No se incluyen fotografías ni datos privados. No cambia el esquema de base de datos ni windows.yml; compilación manual.

## Histórico (FIX15 prevalece)

# ÁGORA v0.6.13 — BLOCK 06 — FIX13

- Círculos, cuadrados y diseños regulares alternativos: una ruta automática común tanto al importar como al restablecer. Los cuadrados ya no abren el diálogo de numeración. Si no se reconoce la hoja con suficiente seguridad, se ofrece la misma ventana de ajuste (sin seleccionar previamente el tipo de plantilla), conservando la imagen mientras se ajusta.
- Numeración automática por orden de columnas en hojas regulares completas, usando la configuración del examen; se ignoran casillas físicas sobrantes al trasladar respuestas al examen. No se presupone numeración fiable de páginas parciales o arbitrarias: ajustar manualmente si no se puede identificar. El lector no incorpora aún OCR general de numeración impresa.
- Mejora de color: canal de contraste para contornos coloreados, eliminación de tinta impresa repetida de las máscaras de marcas y distinción de rayas rojas frente a fondos rosas o magenta. Detector geométrico adicional para cuadrículas regulares sin marco y con posiciones diferentes de la plantilla conocida. La imagen original se conserva; no se promete identificar tinta indistinguible de la impresión ni diseños arbitrarios.
- Botones de ajuste compactos, texto centrado; se conserva la vista previa y aplicación explícita. No cambia el motor de puntuación, las anulaciones, las reservas, la base de datos ni el QR. No modificar windows.yml; compilación manual.
- Pruebas locales: 27 pruebas OMR anteriores + 4 nuevas + 57 de otros módulos = 88 superadas por grupos. 27 pruebas GUI pendientes en Windows. Comprobaciones adicionales con los archivos de referencia externos: plantilla rosa en blanco (120 ordinarias, 9 reservas, sin falsas anulaciones), TEST 10 (103 propuestas, 8 blancos, 1 duda en 112 preguntas) y plantilla corregida original (106 propuestas, 1 duda en 107 preguntas). Las nuevas fotografías de color que fallaron en el ordenador del usuario no están adjuntas, por lo que no se han reproducido directamente. No se distribuye material privado.

## Histórico (FIX13 prevalece)

# ÁGORA v0.6.11 — BLOCK 06 — FIX11

- Ajustar alineación abre una vista previa común para círculos y cuadrados desde la fotografía conservada. Restablecer automática ejecuta los detectores originales (en cuadrados se confirma la numeración). Ajuste por bloques y, en la plantilla conocida, por referencias. En el ajuste por bloques se puede volver a la lectura automática sin reimportar. Los cambios se previsualizan con las casillas verdes antes de aplicar; cancelar conserva la lectura anterior. Las anuladas y las respuestas que difieren de la propuesta previa se preservan al reajustar sus mismas preguntas.
- Anulada disponible en Respuestas de ambos correctores (X por teclado en manual). Se registra en el intento, no en el solucionario compartido. Las anulaciones de la clave y las del intento se combinan sin duplicarse; se usan tantas reservas válidas como anuladas ordinarias, por orden. Las reservas anuladas no sustituyen a nadie. Si faltan reservas necesarias, se avisa antes de contarlas como blancas; si no se necesitan, no afectan a la nota.
- Recortes de ajuste manual por bloques: geometría individual de fila, con previsualización horizontal. No cambia el algoritmo automático de círculos ni cuadrados, ni la clasificación de marcas.
- Compatible con la base de datos actual. La selección Anulada se guarda como X en las respuestas del intento; no se modifican simulacros anteriores al abrirlos. No requiere actualizar windows.yml. Compilación manual en Actions.
- Pruebas: 79 pruebas no gráficas superadas en la suite previa al ajuste final de recortes; dos pruebas específicas de recortes guiados superadas después (una de ellas nueva). 25 pruebas GUI pendientes en Windows (PySide6 no disponible aquí), incluido el nuevo flujo de alineación y guardado de anulaciones.

# ÁGORA v0.6.10 — BLOCK 06 — FIX10

- Corrige la importación de NumPy (`np`) en el diálogo de numeración introducido en FIX09. No cambia la lectura, el QR ni el almacenamiento. Se conserva la prueba gráfica de restablecimiento. Compilación manual: no modificar windows.yml.

# ÁGORA v0.6.9 — BLOCK 06 — FIX09

- Numeración de hojas: botón Restablecer para recuperar los números iniciales propuestos sin volver a importar por QR/PC. Si se cancela el ajuste por bloques o se introduce numeración inválida, se vuelve al diálogo de numeración con la imagen conservada.
- Casillas cuadradas: se conserva la orientación y proporción de la foto en la previsualización. Se intenta leer sin transformar la hoja globalmente; si la lectura previa rectificada resulta necesaria o ambas propuestas no coinciden, se conserva la ruta de lectura del FIX08 y se proyectan sus posiciones sobre la foto sin deformar. Cada fila tiene cuatro vértices propios para dibujar la superposición y enderezar el recorte, sin arrastrar las filas vecinas. La corrección de círculos no cambia.
- Las coordenadas de fila se guardan en los metadatos de lectura junto a la imagen. Se leen también los archivos guardados sin esta geometría; para actualizar recortes de un simulacro antiguo, reimportar la hoja y guardar. No cambia el esquema SQLite ni el flujo QR.
- Prueba con fotografía de referencia TEST 10: 103 letras, ocho blancos y una duda (92), en 112 preguntas. No certifica exactitud letra a letra ni nota. 75 pruebas no gráficas superadas por grupos, 23 GUI pendientes (sin PySide6 en este entorno). No se incluyen fotografías privadas. Compilación manual: mantener windows.yml, pulsar Run workflow.

## Histórico (FIX09 prevalece)

# ÁGORA v0.6.8 — BLOCK 06 — FIX08

- Círculos A–C: nueva detección de contornos impresos en cada columna, ajustando los extremos, las 30 filas, la curvatura y los centros individuales. Comprueba la forma circular frente a la cuadrada y la evidencia por columna; si necesita recurrir a los detectores anteriores, verifica y refina todas las columnas antes de aceptar sus centros. No acepta directamente una cuadrícula global descentrada.
- No se modifica el lector de cuadrados, reservas, puntuación, QR, biblioteca, estética ni almacenamiento. Las imágenes y lecturas guardadas no se recalculan automáticamente: reimportar la hoja o usar Ajustar alineación > Alineación automática, confirmar y guardar. Se mantienen los tamaños de diálogos del FIX07.
- Validación con la foto de S24 visible en las capturas del usuario, incluida una reconstrucción de la captura alineada (eliminando la superposición verde en la medida posible). No disponemos del fichero original de esta hoja; la comprobación es geométrica, no certifica sus respuestas ni nota. No se incluye material privado en el paquete.
- Compilación manual: no cambiar windows.yml; subir archivos y pulsar Run workflow. Pendiente validación del EXE en Windows.

## Histórico (FIX08 prevalece)

# ÁGORA v0.6.7 — BLOCK 06 — FIX07

- Todos los botones grandes (Inicio, Mi temario e importación PC/móvil) comparten un componente con icono y texto centrados como conjunto. No se cambian los iconos laterales de navegación ni el logotipo.
- Círculos A–C conocidos: ajuste independiente por columnas y refinamiento local de cada fila. Se comprueba la cobertura de las 30 filas, los extremos, separación de casillas y coherencia entre columnas; se conserva el algoritmo anterior como respaldo. Se prueba primero la geometría conocida y después la de cuadrados. Se mantiene la numeración confirmada de los bloques de cuadrados y la lectura de reservas.
- Diálogos de alineación y numeración limitados a la altura de pantalla; no modifica corrección, almacenamiento, configuración ni transferencia. No requiere modificar windows.yml: conserva el disparo manual y la prueba del EXE. FIX07 pendiente de validación Windows.
- Validación adicional con la imagen de la captura de S24 (no con la foto original de máxima resolución): alineación de 120 filas automática y por cuatro referencias. No valida la nota de S24 ni garantiza todas las lecturas; usar la revisión de pendientes. Se conservan las pruebas de los documentos anteriores. Ningún documento privado incluido.

## Histórico (FIX07 prevalece)

# ÁGORA v0.6.6 — BLOCK 06 — FIX06

- Dos campos seguros en Configuración: preguntas ordinarias y reservas. Se conservan las cantidades previstas separadas de las detectadas por el solucionario. Si difieren, se avisa al importar y antes de corregir; tras aceptar la corrección se usan las cantidades del solucionario. Si no se acepta, vuelve a Configuración o carga el solucionario correcto. No se inventan claves ni se eliminan preguntas silenciosamente.
- Reservas pendientes: si todas las ordinarias están registradas, se permite corregir tras aviso explícito. El aviso distingue reservas no utilizadas y las necesarias para sustituir anuladas. Las pendientes se convierten en blancas solo al aceptar; las preguntas ordinarias sin resolver siguen pendientes. Se admiten prefijos R-1 en solucionarios y numeración por bloques.
- Lector flexible: conserva el OMR original de círculos A–C y añade detección geométrica de bloques de casillas cuadradas conectadas, con confirmación del número inicial de cada bloque. Distingue opciones impresas y válidas, y marca para revisión las opciones inválidas. Ajuste guiado por cuatro centros para otras cuadrículas regulares de 2–5 opciones y 2–120 filas por bloque. Indicar R1, R4… cuando sean reservas en la misma página o en otra. No es OCR universal de numeración; requiere confirmar la estructura de nuevos diseños. Tinta azul; rojo informativo. Las hojas atípicas todavía pueden requerir corrector manual. No se incluye aún el guardado de modelos de hoja.
- Importación única de respuestas PC/QR: hasta 20 archivos/páginas por sesión, 100 MiB total, con páginas de ordinarias, reservas o mixtas, numeradas por bloque. Conserva imágenes y recortes de cada página en el mismo esquema SQLite 8; no modifica datos existentes. Se rechazan numeraciones duplicadas y sustituciones parciales de páginas para evitar mezclas. No abrir lecturas nuevas multipágina con EXE anteriores.
- Mi temario: icono y nombre centrados verticalmente, separación reducida.
- Compilación manual: actualizar una sola vez `.github/workflows/windows.yml` con el archivo incluido en este ZIP (si la carpeta oculta no se sube desde la web, editar el archivo existente y pegar su contenido completo). Subir el resto del paquete a GitHub si aún no está actualizado. En Actions > Compilar Agora Windows > Run workflow, elegir main y pulsar Run workflow. No hay compilaciones automáticas por push. Los artefactos nuevos caducan tras 3 días; conservar localmente los EXE. No instalar Python. Se conservan las pruebas y la prueba de arranque del EXE. FIX06 pendiente de validación Windows. No publicar documentos privados ni bases de datos.

## Registro histórico (prevalecen las reglas de FIX06)

# ÁGORA v0.6.5 — BLOCK 06 — FIX05

- Mi temario es una raíz con dos tarjetas cuadradas. Cada tarjeta abre su propia pantalla, con botón de vuelta a Mi temario. Nuevo icono de libros. Mis temas continúa pendiente del BLOCK 09.
- Importar soluciones en un corrector solo carga el solucionario del examen. Los bytes originales se conservan localmente para consultar y guardar el examen; no crean una entrada en la biblioteca ni cuentan como coincidencia. Guardar plantilla es una acción explícita. Desde Mis plantillas, Confirmar la lectura lleva al aviso de coincidencias (si procede), seguido del diálogo de nombre con el nombre del archivo sugerido. Desde los correctores Guardar plantilla sigue el mismo proceso. Cancelar no registra una plantilla. Biblioteca única para ambos correctores.
- Eliminar plantilla desde biblioteca o correctores: confirmación con cantidad y nombres de los simulacros asociados; si se acepta, elimina en una transacción la plantilla y los intentos asociados, así como sus borradores. Los intentos sin vínculo explícito no se eliminan por tener el mismo patrón. Los originales pueden conservarse internamente para intentos independientes. Identificadores de plantilla no reutilizables. Migración conserva las plantillas existentes, incluidas las que versiones anteriores registraron automáticamente; no registra nuevos documentos huérfanos y desvincula referencias antiguas inexistentes o claramente incompatibles en lugar de borrar intentos.
- Si se guarda una plantilla durante un examen, guardar progreso conserva su vínculo. Los intentos guardados antes de crear la plantilla que no se vuelvan a guardar permanecen independientes. No cambia OMR ni puntuación. SQLite esquema 8: hacer copia de datos con Ágora cerrado antes de actualizar; no abrir BD migrada con EXE anterior.
- Subir paquete completo a GitHub, conservar windows.yml. No instalar Python. Pruebas locales y pendientes en TESTS.txt.

## Registro histórico (las reglas anteriores quedan sustituidas por FIX05)

# ÁGORA v0.6.4 — BLOCK 06 — FIX04

- Biblioteca compartida entre correctores y Mi temario > Mis plantillas. Importación confirmada registra automáticamente una plantilla con el nombre de archivo; Guardar plantilla permite nombrarla o guardar otra copia. Coincidencia de patrón exacto (ordinarias, reservas y letras, incluidas anuladas) avisa y permite sustituir o guardar otro nombre. No altera intentos archivados.
- Una ficha por plantilla con original y clave interpretada; orden A–Z, Z–A, reciente, antigua; tamaño y fecha/hora local. Las fechas antiguas no registradas se muestran como desconocidas. Originales huérfanos previos se recuperan cuando el lector puede extraer sus soluciones, o quedan consultables para registrar más tarde. Eliminar una plantilla oculta su ficha, conserva originales necesarios para consultas de intentos.
- Importación de hasta 20 solucionarios PDF/DOCX por sesión (100 MiB total), PC y QR, revisión individual. Lector de respuestas mantiene su límite de dos hojas. PDF se visualiza dentro de Ágora; DOCX vista de texto y exportación del original. Imágenes/escaneos sin texto no admitidos como solucionarios.
- Botones de Mi temario con iconos, acciones compactas y textos redundantes retirados. Mis temas se mantiene para BLOCK 09. SQLite esquema 7; hacer copia de datos antes de actualizar y no abrir con EXE anterior. No cambia motor de corrección ni OMR. FIX03 validado por usuario. FIX04 pendiente Windows.
- Subir paquete completo, conservar windows.yml actual. No instalar Python. Pruebas locales en TESTS.txt; interfaz pendiente porque PySide6 no está disponible aquí.

---

# ÁGORA v0.6.3 — BLOCK 06 — FIX03

## FIX03 — biblioteca y nuevo ciclo del simulacro
- Al entrar desde Inicio o el menú lateral en cualquiera de los correctores se inicia un simulacro nuevo. Solo Mis simulacros abre intentos archivados. Al salir, guardar y salir archiva; salir sin guardar descarta el borrador y conserva la última versión archivada; cancelar mantiene la pantalla. Se mantiene el guardado temporal interno durante el trabajo, pero no se ofrece recuperación automática al entrar. Los antiguos borradores sin archivar no reaparecerán.
- Si el examen está vacío, la plantilla elegida se carga automáticamente. Si ya existe trabajo, seleccionar una plantilla no lo cambia; Usar plantilla permite sustituirla explícitamente previa confirmación. Consultar es siempre de solo lectura.
- Mi temario > Mis plantillas muestra los documentos originales (PDF/DOCX) aceptados en ambos correctores y las plantillas reutilizables. El PDF se consulta dentro de Ágora y puede guardarse una copia; Word conserva sus bytes y permite exportar copia. Los originales se archivan automáticamente y se deduplican por contenido y extensión. No se pueden recuperar los archivos originales de importaciones anteriores: se conservan las letras y plantillas antiguas; reimportar para archivar el archivo. Eliminar una plantilla o intento no borra los originales. Mis temas sigue pendiente de BLOCK 09.
- SQLite esquema 6 conserva los datos anteriores. Realizar copia antes de actualizar. No usar una base migrada con EXE anteriores. No se modifica OMR ni puntuación.
- Las notas históricas de versiones anteriores se incluyen a continuación; las reglas de FIX03 prevalecen.

Actualización acumulativa. Subir agora, assets, tests, scripts y archivos de raíz a GitHub. Mantener windows.yml del BLOCK 05 FIX01. No instalar Python. Guardar una copia de la carpeta de datos con Ágora cerrado antes de actualizar: se migra de SQLite 4 a 5; no abrir esa BD con un EXE anterior.

- Quitar plantilla: deselecciona el solucionario cargado y, previa confirmación, limpia las respuestas asociadas del borrador sin eliminar plantillas ni simulacros archivados. Conserva los datos de configuración visibles. Si solo se había seleccionado una plantilla y se rechazó su carga, se puede deseleccionar sin modificar el solucionario importado independiente.
- Números pendientes en el corrector manual: rosa más intenso; el guion registrado como blanco no cuenta como pendiente. El cursor conserva su borde resaltado.
- Persistencia óptica: guarda las imágenes de página a la resolución de lectura (no el PDF/fichero original), imágenes alineadas y coordenadas de recorte, junto con las respuestas revisadas. SQLite guarda snapshots PNG sin pérdida, compartidos entre borrador e historial y eliminados al quedar sin referencias. Recuperar sin nueva importación, consultar en Respuestas > Ver hoja y casillas (Hoja original / Casillas leídas). Los simulacros de versiones anteriores no guardaban imágenes: no pueden recuperarse retroactivamente; reimportar si se necesita y guardar de nuevo. El tamaño de la BD aumenta con las fotos.
- Ajustar alineación sustituye el ajuste de esquinas del papel: señalar los centros en orden 1A, 91C, 120C, 30A (ordinarias) o R1A, R7C, R9C, R3A (reservas). Zoom ×2/×3, deshacer y reiniciar puntos; alternativa Alineación automática. Si la nueva lectura falla se conserva la anterior. Si la detección inicial falla se ofrece indicar tipo de hoja y ajustar manualmente. El ajuste que sí se acepta vuelve a interpretar la página (con confirmación si ya estaba cargada); revisar cambios antes de corregir. Sigue siendo específico de la plantilla 120+9 A/B/C.
- 54 pruebas no gráficas superadas y 15 GUI pendientes (PySide6 no disponible). Hoja real: tanto alineación automática como manual por círculos reproducen 106 propuestas y la 33 pendiente; al elegir B, 74 aciertos, 33 errores, 5,89. Reservas reales sin marcas: nueve blancos con ambos métodos. La prueba del EXE comprueba también recuperación de imágenes. Pendiente probar diálogos, zoom, reapertura visual y EXE en Windows. No se incluyen documentos privados.

---

# ÁGORA v0.6.1 — BLOCK 06 — FIX01

Actualización acumulativa sobre v0.6.0 validada por el usuario (nota 5,89; 74 aciertos, 33 errores). Sin cambios en SQLite, dependencias ni windows.yml. Subir agora, assets, tests, scripts y archivos de raíz. No instalar Python en Windows. Nombre de artefacto dinámico.

- Alineación del lector: ajuste proyectivo de la cuadrícula ordinaria y afín de reservas mediante detección de círculos; ajuste local por fila. Si la geometría no es fiable se rechaza. Continúa especializado en la plantilla A/B/C 120+9. Revisión de recortes y confirmación de lectura antes de corregir.
- Pantalla de respuestas compacta: elimina texto redundante, contador breve, acciones de reinicio y corrección en una sola fila. Se conservan avisos de error, dudas y confirmaciones.
- Al elegir una plantilla se carga automáticamente sin abandonar configuración. Si hay un intento activo se pide confirmación; No permite consultar o eliminar la plantilla seleccionada sin sustituir el intento. Volver a elegirla permite cargarla. Se elimina el botón Cargar plantilla. Consultar y Eliminar permanecen.
- Historial: etiqueta Corrección manual/automática en cursiva rosa al lado del nombre.
- Las fotos no se persisten; igual que en v0.6.0. Las soluciones y respuestas sí.

Pruebas: 49 no gráficas superadas, 13 GUI pendientes (PySide6 no disponible localmente). Con documentos reales, 120 recortes ordinarios y 9 de reserva inspeccionados visualmente; 106 propuestas de 107, pregunta 33 débil (B), 74/33 y 5,89 tras confirmar B. Plantilla vacía 120+9 blancos. No garantiza precisión con otras fotos. Pendiente comprobar visualmente EXE y flujo de plantillas en Windows.

## Historial

# ÁGORA v0.6.0 — BLOCK 06 — RC1 (integra ajustes del BLOCK 05)

Actualizar con el paquete completo: subir agora, tests, assets, scripts y archivos raíz. Mantener el windows.yml del BLOCK05 FIX01 (ya incluye prueba del ejecutable real y nombre dinámico). Sin instalar Python en Windows.

Ambos correctores comparten el asistente de configuración, solucionario, respuestas y resultado. En automático, las respuestas se importan por un único botón PC/QR, hasta dos archivos y dos páginas en total, 100 MiB agregados por carga. Puede cargar primero reservas o principal, o añadir la otra página después. Reconoce la distribución de casillas de la plantilla conocida (no OCR general de la numeración), y recentra las reservas por detección de círculos. Solo compatible con el modelo de referencia A/B/C de 120 preguntas ordinarias y 9 reservas como máximo. Fotos completas, verticales, PDF/JPG/JPEG/PNG; HEIC, otras tintas y modelos no soportados. Si el modelo no coincide, rechazar la lectura. Se ignoran las casillas sobrantes según solucionario. Azul claro y ausencia de azul se proponen automáticamente (la ausencia se interpreta como blanco bajo la hipótesis de uso exclusivo de azul); rojo informativo, débiles/dobles y rojo sin azul pendientes. El filtro permite revisar solo pendientes o todas; confirmar el conjunto antes de calificar. No certifica precisión universal. La selección puede modificarse; el motor no cambia.

SQLite migra de esquema 3 a 4, conserva datos y plantillas, añade borrador automático independiente, historial con modo y reapertura correcta. Guarda respuestas, soluciones y configuración; las fotos y recortes no se guardan en la BD, solo se conservan en memoria mientras se trabaja en el intento. Al recuperar después de cerrar, se conservan letras, pero no recortes; reimportar para comprobar visualmente. Hacer copia de la carpeta de datos antes de actualizar; no abrir BD migrada con versiones anteriores.

48 pruebas no gráficas superadas, 12 GUI pendientes por no disponer de PySide6. Probados los dos documentos reales: clasificación y recorte de reservas centrado; en las 107 preguntas del examen, 105 propuestas (72 iguales al solucionario y 33 distintas), 2 pendientes (33 y 60). Plantilla rosa vacía: 120+9 propuestas de blanco. No prueba exactitud letra por letra. QR probado por HTTP local, no en iPhone físico. Windows y EXE pendientes. No distribuir documentos privados.

## Registro de versiones anteriores

# ÁGORA v0.5.1 — BLOCK 05 — FIX01

Actualiza PyInstaller a 6.22.3, añade la dependencia interna de NumPy 2.3 y comprueba el EXE real (arranque Qt, ventana, lectura OMR PNG y PDF) antes de publicar el artefacto. No modifica el esquema de datos ni el lector. Actualizar también windows.yml. Prueba del EXE en Windows pendiente de GitHub Actions.

# ÁGORA v0.5.0 — BLOCK 05 — RC1

Actualizar desde el paquete completo: subir agora, assets, tests, scripts y los archivos raíz. Editar `.github/workflows/windows.yml` en GitHub y sustituir su contenido por el incluido en el ZIP (la carpeta oculta puede omitirse en la subida web). El nombre se obtiene automáticamente del código. Mantener el EXE anterior STABLE. No modifica el esquema SQLite.

Corrector automático: espacio de prueba del lector óptico, no corrige ni archiva todavía. Importar hoja principal PDF de 1–2 páginas o foto JPG/PNG desde PC o QR. Página de reservas por separado si se usa una segunda foto. Seleccionar página, comprobar alineación, ajustar cuatro esquinas si es necesario, revisar recortes y confirmar respuestas. Los resultados de la lectura permanecen en memoria mientras el programa está abierto. No se consideran válidas las sugerencias sin revisión; tinta negra y ausencia de azul requieren comprobación. Solo compatible con la plantilla de referencia de 120+9 A/B/C, orientada verticalmente y con papel completo. No incluye soporte HEIC ni otros diseños. Para fotografiar: luz uniforme, sin reflejos, papel plano, azul para original, rojo para correcciones. No se incluyen documentos privados.

Pruebas: 44 no gráficas superadas, 11 GUI omitidas por falta de PySide6. La muestra real produjo 106 sugerencias en 107 preguntas (73 coincidentes con el solucionario, 33 no coincidentes, pregunta 60 dudosa); pregunta 33 azul débil. No equivale a exactitud verificada letra a letra. Hoja en blanco y página de reservas de la muestra sin sugerencias azules. Pendiente ejecución Windows y prueba móvil con foto.

---

# Historial de la versión anterior (v0.4.2)

Corrector manual: se importa el solucionario PDF digital o Word .docx y se introducen a mano las respuestas personales. Conserva motor, identidad y datos locales del BLOCK 02 FIX01. La importación PC/QR es un módulo reutilizable, actualmente recibe un documento por sesión. En esa versión no se incluía OMR ni imágenes. Los solucionarios deben contener números y letras explícitos; la numeración automática de Word y diseños no reconocidos pueden requerir guardar en PDF o adaptar el archivo.

## Actualizar
Descomprime el ZIP. Desde la raíz de Agora (main), Add file > Upload files, arrastra las carpetas agora, tests y los tres archivos README.md, ROADMAP.md, TESTS.txt. Commit changes. No toques windows.yml ni requirements-build.txt: el flujo existente instala requirements.txt y recoge assets. En Actions descarga el artefacto del nuevo commit (aunque conserva el nombre BLOCK01). Debe abrir v0.4.2 · Block 03–04. No necesitas instalar nada en Windows.

## Flujo
1. Configuración: nombre, penalización, nota máxima y suelo opcional de cero. Las preguntas y reservas se detectan al importar; no se editan en configuración. El número de opciones se confirma exclusivamente en la revisión de importación (una letra máxima no demuestra cuántas opciones tenía el examen). Si existe solucionario, la configuración muestra un resumen de solo lectura.
2. Soluciones: importar documento > Desde PC (o arrastre) / Desde móvil. En móvil: cámara, misma red privada, seleccionar PDF o DOCX y enviar. Si Windows pregunta, autorizar redes privadas, no públicas. El QR es temporal (5 minutos), con token aleatorio y sin nube. HTTP local sin cifrado; usar solo una red de confianza. Límite 100 MB, una transferencia por sesión. Se cierra al aceptar/cancelar/caducar. Los originales no se guardan automáticamente. Se guarda el solucionario estructurado y su nombre.
3. Revisar todas las soluciones y número de ordinarias/reservas. Los huecos internos y duplicados bloquean la importación. No se puede detectar un final truncado si no hay un recuento de referencia; verificar total. Confirmar e importar. Corregir incidencias puntuales si es necesario. Guardar plantilla de respuestas opcional. Las plantillas/borradores completos anteriores se conservan como excepción de compatibilidad. Un nuevo examen exige importación o plantilla guardada.
4. Respuestas personales: teclado/ratón; A–E, guion para blanco, retroceso para pendiente, flechas arriba/abajo. Navegación superior directa. Corregir para ver nota y detalle; el motor no cambia. Guardar progreso archiva el intento en Mis simulacros. El historial básico permite abrir intentos en curso y corregidos; exportación, organización avanzada y estadísticas siguen pendientes.

Regla de reservas y puntuación: reemplazo por orden ascendente; sin reservas válidas suficientes, se reduce denominador. Penalización de 1/3 provisional y configurable. Migra SQLite de esquema 2 a 3, conservando el borrador, las plantillas y los ajustes. No usar un EXE antiguo con la base de datos ya migrada. No se incluyen documentos privados.

## Guardado y recuperación
- Guardar plantilla de respuestas conserva exclusivamente el solucionario y la configuración reutilizable.
- Guardar progreso archiva el intento actual, sus respuestas, la configuración, el punto del asistente y su estado de corrección. Guardar de nuevo actualiza el mismo intento; iniciar uno nuevo crea otro registro cuando se guarda.
- Si sales con cambios sin archivar, puedes guardar y salir, salir sin guardar en el historial (conservando el borrador de recuperación), o cancelar. Al volver a entrar, continuar, iniciar uno nuevo (descarta solo el borrador) o cancelar. Los intentos archivados se mantienen en SQLite y se pueden abrir desde Mis simulacros.
- Se conserva un único borrador de recuperación activo. Los cambios de configuración aún no aplicados se conservan al salir normalmente o guardar progreso; no se garantiza su recuperación si se interrumpe el proceso abruptamente.
- El QR tiene una pantalla separada; la dirección HTTP queda oculta y el selector de IP se muestra al pulsar «¿Problemas de conexión?». No se ha cambiado el protocolo local. Límite de 100 MiB por archivo, no ilimitado; los PDF de soluciones mantienen el límite de 300 páginas.

## Pruebas
37 pruebas no gráficas superadas, 11 gráficas pendientes por falta de PySide6 en este entorno. Incluye migración de esquema 2, independencia de borrador y simulacros archivados, actualización de un intento y transferencia HTTP loopback de 26 MiB. No se ha comprobado visualmente esta revisión en Windows. No se ha probado una carga completa de 100 MiB. Ver TESTS.txt. No declarar STABLE hasta validar.

## FIX02
- Mis simulacros: Eliminar con confirmación explícita Sí/No (No por defecto). Si coincide con el intento activo, se elimina también su borrador, avisando antes; otros intentos y plantillas no se tocan. Se mantiene el esquema 3.
- Configuración simplificada: sin campos manuales redundantes de preguntas, reservas y opciones. Se conservan los datos importados al cambiar el baremo.


## BLOCK 06 — FIX12 — v0.6.12
- Ajuste común para círculos y cuadrados: elegir una columna detectada, señalar los cuatro centros de esa columna, previsualizar y aplicar. Las demás columnas se conservan. Redefinir bloques reconstruye una página si la detección inicial fue incorrecta. Restablecer automática usa la imagen guardada.
- Se rechazan encuadres desproporcionados y bloques que se solapan con otras preguntas.
- Una raya roja que atraviesa la fila deja la respuesta pendiente con «Posible anulada · tachadura roja · revisar». Una cruz roja aislada sigue siendo informativa. La anulación requiere confirmación del usuario; no se modifica el motor de notas.
- Las cuatro pruebas de regresión añadidas pasan localmente. La prueba gráfica común queda pendiente de GitHub.

### v0.6.23 · BLOCK 06D · FIX02
- Las tres secciones de Mis modelos calculan el tamaño de sus tarjetas fuera de la zona recortada, incluso al volver a la pantalla. Se mantiene la animación de 280 ms.
- La importación de modelos en blanco se centraliza en Mis modelos; la biblioteca se denomina Modelos en blanco aprendidos.
- Edición de modelos aprendidos: añadir páginas por PC/QR, quitar la página visible, reordenar y confirmar la revisión. Actualización transaccional con el mismo identificador; los archivos originales se conservan íntegros como respaldo y pueden reimportarse para recuperar páginas retiradas.
- Límites visibles en los campos del generador (mín./máx.) y aviso para valores escritos fuera de rango.
- Búsqueda de plantillas en ambos correctores mediante su biblioteca compartida: filtra sin alterar el simulacro, ignora mayúsculas y tildes; Intro permite seleccionar una coincidencia única con las reglas habituales de confirmación.
- Repasar respuestas sustituye a Repasar errores. Frases de inicio variables, respetando el saludo nominal personalizado existente.
- El OMR diferencia las filas oscuras de una cuadrícula de cuadrados verificada de las cabeceras sólidas; se mantienen las verificaciones geométricas y de numeración OCR. Las anotaciones manuscritas fuera de las casillas no se convierten en reservas.
- Compilación manual mediante workflow_dispatch. No incluye fotografías ni documentos de usuario en el repositorio.

## v0.6.24 · BLOCK 06D · FIX03

- Correctores: sugerencias de búsqueda por nombre, sin tildes ni distinción de mayúsculas. Al elegir una sugerencia se selecciona su ID en el desplegable. Se mantiene la protección de un borrador ya activo.
- Editor de modelos: Intro confirma el valor numérico (o muestra el aviso y recupera el anterior) sin activar botones del diálogo ni abrir el selector de color.
- QR reutilizable: cámara, fototeca y archivos. Soluciones y respuestas automáticas admiten PDF, DOCX, JPG/JPEG y PNG, con validación por destino y 100 MB por envío. Los solucionarios fotográficos utilizan Tesseract local y revisión del listado; un PDF escaneado también admite OCR. Un solucionario por importación (PDF multipágina permitido). Los Word de respuestas admiten listados numerados o hojas insertadas como imágenes; enviar listados Word y hojas ópticas en lotes separados. No se admite DOC antiguo ni HEIC directo.
- Anulaciones reversibles: se guarda la respuesta anterior en `annul_originals`, independiente de la plantilla común, sin cambiar la fórmula de nota. En Resultado, selecciona una fila y pulsa Anular / restaurar pregunta; en manual también puedes pulsar Anulada de nuevo, y en automático el desplegable ofrece Restaurar respuesta original. Guarda progreso para conservar la modificación. Las anulaciones del solucionario se editan en Soluciones. Si no había respuesta anterior (versiones antiguas o pregunta pendiente), debes indicar la original al restaurar. R1, R2... se utilizan por orden solo si son necesarias. Si las reservas disponibles no cubren todas las anuladas, se conserva la regla anterior de excluir las no sustituidas del denominador.
- Soluciones numeradas consecutivamente: si coinciden exactamente con el total configurado de ordinarias y reservas y no hay prefijo R, se pide confirmar la separación de las últimas reservas.
- El código OMR geométrico no ha cambiado. El envío de fotos de soluciones y lectura de texto utiliza OCR, no OMR.
- GitHub Actions sigue siendo manual (workflow_dispatch); ejecutar una vez terminada la subida.

Validación local: 74 pruebas dirigidas aprobadas en la revisión final, comprobación sintáctica Python y JavaScript. Las pruebas de interfaz nuevas y anteriores necesitan PySide6/Windows y quedan pendientes de la compilación de GitHub. El conjunto anterior, durante la revisión, pasó 128 pruebas técnicas y omitió 40 pruebas Qt. No se ha probado la cámara/fototeca en un iPhone real.

## v0.6.25 · BLOCK 06D · FIX04

- Sugerencias del buscador de plantillas: filas alternas rosa pastel, separación, hover y selección de alto contraste; puntero de mano. No cambia el filtrado ni la carga de plantillas.
- QR: de nuevo un único selector de archivos y un botón de envío. En destinos que admiten imágenes se retira `accept` para dejar al navegador ofrecer su selector nativo (cámara, fototeca y archivos, según iOS); la validación de extensiones y tamaño continúa en el servidor. No admite HEIC directo. Los destinos exclusivamente documentales mantienen sus filtros. Sin cambios en sesión, plazo y rutas.
- OCR de solucionarios: si la lectura de texto normal falla, identifica columnas por densidad de tinta, separa encabezados de reserva explícitos y vuelve a leer las filas. Si un número no coincide con la secuencia se vuelve a reconocer su recorte; no se rellena por inferencia. Las letras dudosas se releen con el alfabeto de respuestas. Se rechazan duplicados, huecos y resultados incompletos detectados. Se mantiene la revisión antes de aceptar. El motor geométrico OMR y el baremo no cambian.
- Prueba local con fotografía aportada: simulacro 19, 120 ordinarias y 9 reservas; 129/129 coincidentes con transcripción visual. La foto no forma parte del paquete ni del repositorio. Nueva prueba sintética de tres columnas y reservas. Pendientes de validar en Windows y Safari de iPhone.
- Compilación exclusivamente manual (`workflow_dispatch`).

## v0.6.26 · BLOCK 06D · FIX05

- Corrige la incidencia de la compilación Windows 94: el OCR de columna puede devolver un número y punto sin letra (`3.`). Se recupera únicamente si existe un componente de tinta de tamaño compatible con una letra, releyendo ese recorte con varios modos OCR si es necesario. Se mantiene el rechazo de respuestas ausentes, duplicados y numeración incompleta.
- Se conserva la prueba original de FIX04 y se añaden dos regresiones: omisión de una letra por el OCR (incluidas reservas) y ausencia real de una letra en el papel. Prueba privada del simulacro 19: 129/129 coincidencias con la transcripción visual, no incluida en el paquete.
- No cambia OMR, QR, interfaz, base de datos, baremo ni workflow manual. Pendiente validar Windows (Tesseract 5.5.3) y iPhone; el entorno local usa Tesseract 5.5.0 y carece de PySide6.

## v0.6.27 · BLOCK 06D · FIX06

- Corrige la compilación Windows 95: además de `3.` (letra perdida), el OCR puede devolver `.a` (número perdido), ambos campos incompletos o una línea omitida. Recupera los campos desde recortes físicos de la fila, con alfabetos independientes, varias escalas y modos. Si no coincide el número de líneas, vuelve a leer filas físicas individualmente sin desplazar las preguntas. Se exige tinta visible de tamaño compatible; no se reconstruye un número a partir de la secuencia si no lo reconoce el OCR. Se mantienen la validación de duplicados, huecos y reservas y la revisión previa.
- Conserva las pruebas de FIX04/FIX05. Añade seis regresiones para pérdida de número (incluidos inicios de columna y reservas), ambos campos, fila omitida, número y letra ausentes en el papel, y número visible que el OCR no logra reconocer. La simulación de los textos defectuosos no depende de la versión del motor; las recuperaciones sí ejecutan OCR real.
- Cambios de aplicación limitados a `answer_import.py` y la versión. No cambia OMR de respuestas, QR, interfaz, almacenamiento, baremo ni compilación manual. Windows/Tesseract 5.5.3 y Qt pendientes de validar; entorno local Tesseract 5.5.0 sin PySide6.

# ÁGORA v0.6.28 — BLOCK 06E — RC1

Integración de los modelos propios y en blanco aprendidos en el corrector automático. Basado en v0.6.27, validada por el usuario. No requiere cuenta, API ni conexión externa. Los modelos de Ágora se identifican mediante el QR impreso (no es el QR de transferencia), se registran contra el diseño exacto, y aprovechan las cuatro marcas negras cuando son visibles. Se verifican las casillas impresas antes de aplicar la geometría. Los modelos externos aprendidos se comparan con su imagen de referencia guardada, con registro visual, comprobación recíproca de contornos y contraste de numeración OCR. Se conserva el número de opciones físicas y la numeración de ordinarias y reservas de cada página; el solucionario sigue siendo el que determina qué puntúa.

La clasificación compara tinta nueva con impresión del modelo. El azul claro se propone automáticamente si es inequívoco; dobles marcas, tinta oscura no identificada, rojo aislado sin respuesta clara o posibles anulaciones requieren revisión. No se declara una anulación sin confirmación humana. Se identifica el modelo en «Ver hoja y casillas» cuando la lectura se basa en él. Si no se reconoce el modelo, hay coincidencias ambiguas, el QR está dañado, el modelo original ya no está guardado o la geometría no coincide, el lector universal previo es el respaldo. Si la lectura aprendida deja muchas dudas, se puede preferir la lectura universal cuando la numeración es idéntica y resuelve más respuestas, conservando avisos de posibles anulaciones. El modelo no es requisito para corregir. Los modelos antiguos editados o borrados pueden perder su identificación por QR, pero siguen siendo hojas válidas para el lector universal.

La misma ruta se usa al importar desde PC o QR y en Releer hoja. No cambian el servidor QR, el cálculo de notas, el OCR de solucionarios ni los flujos de biblioteca. No hay nueva migración SQLite. Los registros ópticos guardados incorporan opcionalmente el nombre del modelo; los anteriores siguen abriendo. Se añade una prueba al EXE empaquetado que reconoce y lee un modelo de Ágora. Compilación exclusivamente manual (`workflow_dispatch`). Subir todos los archivos antes de pulsar Run workflow.

Limitaciones: la identificación visual de modelos aprendidos exige suficiente coincidencia de impresión y geometría; fotografías muy deformadas o variantes de impresión pueden usar el lector universal. No se promete lectura perfecta de todas las hojas ni de marcas indistinguibles de la impresión. Pruebas físicas de impresora y cámara, QR móvil y compilación Windows pendientes de validación. No se distribuyen las fotos o solucionarios privados usados en las pruebas.


## Ágora v0.7.0 · BLOCK 07 RC1
Base v0.6.28: usuario confirma 10/12 comprobaciones, pendientes solo dos pruebas físicas de modelos impresos. Mi progreso usa simulacros finalizados y guardados, con notas normalizadas sobre 10, fecha de último guardado, media, extremos, diferencia última/primera, agrupación semanal/mensual, distribución de respuestas evaluables y filtros. Las seis tarjetas de ambos correctores abren listas de solo lectura; se mantiene el detalle anterior y sus funciones de edición. Repasar respuestas consulta únicamente resultados guardados finalizados, sin editar ni duplicar simulacros. Ver en temario queda deshabilitado hasta importar y vincular enunciados y temas. Buscadores en historial, repaso, progreso, plantillas y modelos (Mis temas todavía pendiente). No se modifica el lector, la puntuación, el QR, el almacenamiento ni el flujo manual de GitHub. Validación gráfica y EXE pendientes en Windows; no se declara STABLE.

## Ágora v0.7.1 · BLOCK 07 RC2
Ampliación exclusivamente del BLOCK 07 RC1: Mi progreso incorpora una perspectiva Por tema, buscador de temas, cobertura de respuestas vinculadas, estadísticas por tema y detalle con simulacro, fecha, número, solución, respuesta, resultado y referencia. La perspectiva Por simulacro mantiene sus filtros y gráficas y añade acceso de consulta a las tarjetas. Las respuestas evaluables se agrupan por identificador de tema y ocurrencia (simulacro, número); las reservas solo cuentan cuando sustituyen una anulada, con el tema de la reserva. El porcentaje por tema es aciertos/evaluables, no una nota oficial ni una media de las notas de simulacros. Tabla SQLite aditiva de vínculos confirmados, compatible con la versión anterior, sin modificar registros originales ni el motor de puntuación. No se deducen temas a partir del nombre o las letras de respuesta. La vista Por tema muestra un estado vacío real hasta implementar importación de enunciados/temario y vinculación; el contrato interno Storage.replace_topic_links permite alimentar la vista en ese bloque. La referencia muestra metadatos confirmados; abrir el documento y generar explicaciones queda pendiente. No se incluye información personal ni datos de ejemplo en el programa. Motor OCR/OMR, QR y workflow manual intactos. 58 pruebas locales de los módulos afectados superadas; 3 pruebas gráficas de progreso/temas omitidas por ausencia de PySide6. Pendiente compilación y validación gráfica Windows y dos pruebas físicas del 06E.

## Ágora v0.8.0 · BLOCK 08A · RC1
Base v0.7.1 BLOCK 07 validada por el usuario (30/30, incluidas las pruebas físicas de modelos propios). Biblioteca Mis temas: importación múltiple de PDF, DOCX, JPG/JPEG/PNG desde PC, arrastre y QR reutilizable; cada documento se guarda como un tema independiente con identificador estable, nombre editable, número y bloque opcionales. Original íntegro, fecha, tamaño, huella para detectar duplicados, búsqueda sin distinción de tildes, filtros y orden natural por número/nombre o fecha. Consulta de PDF/imagen, vista de texto de Word, descarga del original y texto extraído consultable con búsqueda interna y referencias reales a página PDF o párrafo Word (no páginas inventadas). Los documentos escaneados sin texto y las imágenes se conservan y se etiquetan como pendientes de extracción; los PDF parcialmente legibles se señalan. El OCR de texto de temario escaneado y la interpretación de enunciados se dejan para siguientes fases. Edición de metadatos y borrado con confirmación; borrar un tema elimina sus vínculos, nunca los simulacros. Nuevas tablas SQLite aditivas; no cambia la versión de esquema previa ni las tablas de exámenes. No hay inferencias de tema ni explicaciones automáticas aún. Sin cambios en OMR, OCR de solucionarios, cálculo de nota, sesión QR o workflow manual. Se añade ruta QR a Mis temas. Pruebas locales: 65 correctas y 4 omitidas por ausencia de Qt (69 ejecutadas); las cuatro muestras Word privadas se extrajeron correctamente, sin incorporarlas al ZIP. Pendiente validación visual, QR real y empaquetado Windows. El usuario ha comunicado fallos aislados del lector con fotos nuevas; se pospone su ajuste hasta nuevas pruebas.

## v0.8.10 · BLOCK 08C FIX07 (en validación)

Se mantienen todas las funciones del FIX06. La clasificación interna sigue siendo genérica y local: no contiene temas precargados, reglas por número de pregunta, servicios de IA remotos ni E5. Cada biblioteca se indexa en función de su propio contenido. El nuevo nivel de recuperación combina evidencia léxica de enunciado y alternativa oficial en pasajes y párrafos vecinos, contrasta con otros temas y conserva preguntas sin vínculo si la evidencia no alcanza el umbral. Una coincidencia de tema no demuestra por sí sola que la respuesta sea correcta. El título del examen limita candidatos únicamente si declara números de tema; numeraciones duplicadas siguen requiriendo resolver el conflicto.

El lector del temario prefiere texto nativo de PDF y Word; los comentarios PDF no forman parte del texto y el subrayado/resaltado no elimina el texto original. Para imágenes y páginas PDF con texto ausente/escaso se incorpora Tesseract local spa+eng, sin enviar documentos a Internet. El render PDF omite anotaciones separadas y se atenúan marcas de color en imágenes. Si la escritura manual está incrustada en la imagen o se superpone al texto, no se puede garantizar separación exacta. La recuperación OCR puede tardar en documentos largos. El EXE incluye los datos de idioma mediante el workflow Windows. «Actualizar temas» reintenta documentos incompletos/escasos ya guardados, conserva originales e IDs y no elimina fragmentos previamente utilizables. Se recalculan asociaciones automáticas con la firma nueva; manuales, correcciones, notas, visor, QR y temporizador se conservan. Diagnóstico de lectura indica detalles OCR y números de preguntas pendientes. No se incorporan explicaciones ni referencias de solución.

Pruebas: ver TESTS.txt. No se distribuye material privado. La interfaz Qt y el EXE Windows deben validarse en GitHub. El motor es léxico contextual, no una garantía de comprensión de cualquier paráfrasis. La precisión temática debe contrastarse con simulacros reales de distintas disciplinas antes de comercializar.

## v0.8.11 · BLOCK 08C FIX08 (en validación)

FIX07: el usuario confirma 22 preguntas sin vincular de 219 (una menos que FIX06). FIX08 conserva el clasificador léxico y añade recuperación semántica local multilingüe mediante `paraphrase-multilingual-MiniLM-L12-v2`, cuantizado ONNX de 118 MB. No es E5; no requiere servicios remotos ni devuelve explicaciones o citas de soluciones. GitHub descarga el modelo y su tokenizador de una revisión fija, comprueba el SHA-256 del ONNX y realiza una prueba real de inferencia antes de empaquetar el EXE. El EXE vuelve a probar la inferencia. Es necesario reemplazar `.github/workflows/windows.yml`, `requirements.txt`, `main.py`, scripts, módulos y pruebas. El modelo solo se activa automáticamente en la aplicación empaquetada; las pruebas unitarias de código fuente mantienen la base léxica salvo activación explícita de `AGORA_TEST_SEMANTIC=1`.

La segunda capa solo evalúa casos no aceptados por la primera, contrasta temas dentro del ámbito y usa enunciado y alternativa oficial (sin distractores, y omitiendo la opción oficial en preguntas negativas o genéricas). Umbrales conservadores iniciales, no probabilidades calibradas. El índice de vectores se conserva en `semantic-v8-cache.sqlite3` junto a la base de datos, reutiliza fragmentos idénticos y es reconstruible; puede borrarse con el programa cerrado si se desea limpiar los vectores derivados. La primera indexación puede consumir más RAM, CPU y tiempo. `Actualizar temas` invalida la caché en memoria, vuelve a evaluar enlaces automáticos y reutiliza vectores válidos. El diagnóstico muestra estado del motor y motivos de abstención disponibles en memoria. Si el motor no arranca, se conserva la clasificación léxica y se indica el fallo. No cambia la base de datos principal, respuestas, visor ni QR. Se mantienen los vínculos manuales y exclusiones.

Validación pendiente: compilación e inferencia real Windows, cobertura y precisión con temarios reales de diversas oposiciones, rendimiento inicial y posterior. No declarar STABLE por cobertura exclusivamente.

## v0.8.12 — BLOCK 08C FIX09 (pendiente de validación)

- Recuperación adicional de preguntas positivas mediante la solución oficial específica y evidencia próxima del enunciado, sin reglas particulares de una oposición. No basta con encontrar la respuesta aislada ni con declarar el ámbito del examen.
- MiniLM: contraste por separado de enunciado y solución. Recuperación adicional si ambos canales convergen con evidencia textual distintiva, o si una solución exacta repetida en un único tema tiene respaldo semántico del enunciado. Los umbrales son heurísticos, no probabilidades calibradas.
- Diagnóstico persistente de los rechazos, candidatos y puntuaciones en `classification-v9-diagnostics.sqlite3` (caché auxiliar, sin enunciados, fragmentos ni explicaciones). No cambia la base de datos principal.
- Se invalida la firma del clasificador para recalcular vínculos automáticos; se mantienen vínculos manuales, documentos, visor, QR y modelo incluido en FIX08.
- Compilar mediante el workflow Windows incluido; pulsar Actualizar temas y comprobar Diagnóstico de lectura. El modelo se obtiene durante la compilación, no en el equipo del usuario.

Validación local: 67 pruebas dirigidas superadas, 2 omitidas por falta de Qt. La batería general no finalizó dentro del límite de ejecución (se detuvo en el lector de plantillas). No se ejecutó MiniLM real ni el EXE Windows en este entorno. La pregunta 81 se probó con pasajes sintéticos: queda pendiente validar la biblioteca real y la precisión global.

## v0.8.13 — BLOCK 08C FIX09A (corrección de compilación)

La compilación 111 del FIX09 se detuvo porque Chocolatey no encontró el paquete fijado de Tesseract. El workflow descarga ahora directamente el instalador Windows de la publicación de Tesseract en GitHub, con tres intentos y una versión de respaldo (5.5.0.20241111). Ambos instaladores se verifican por SHA-256 antes de ejecutar; una discrepancia cancela la compilación. Los valores publicados se consultaron en https://community.chocolatey.org/packages/tesseract y https://community.chocolatey.org/packages/tesseract/5.5.0.20241111. Se verifica la disponibilidad de spa y eng y se mantienen las pruebas previas de OCR, inferencia real y EXE. No cambia la clasificación, el diagnóstico, el modelo, la UI ni los datos del FIX09. Validación local estática; instalación y compilación Windows pendientes de GitHub.

## v0.8.14 — BLOCK 08C FIX10 (contraste de evidencias y navegación)
- Conserva el pipeline de Windows validado en FIX09A, MiniLM local, OCR, base de datos, visor y QR.
- Para respuestas oficiales literales exclusivas de un tema, permite recuperar una pregunta si hay al menos tres referencias y coinciden las dos clasificaciones semánticas (enunciado y conjunto) con márgenes mínimos independientes. No se aplica a preguntas negativas ni respuestas genéricas. Los umbrales generales previos no cambian.
- En las preguntas aún ambiguas, identifica pasajes compartidos por coincidencia de secuencias de ocho palabras (al menos cuatro secuencias y 80 % de cobertura de un pasaje). Contrasta los pasajes independientes, exigiendo similitud y términos distintivos. Los empates sin evidencia independiente se conservan sin asignar.
- El diagnóstico persistente muestra los pasajes compartidos por pares de temas, las puntuaciones independientes y el contraste de la solución literal, sin mostrar extractos o explicaciones de respuestas.
- «Volver arriba» en el menú lateral fijo de los módulos: vuelve al inicio de la pantalla y las tablas visibles, sin cerrar desplegables, cambiar filtros ni navegar a otra pantalla.
- Actualizar temas vuelve a calcular asociaciones automáticas. Los vínculos manuales y exclusiones previas se respetan. Se conserva la caché de embeddings y el contenido original.
- Validación local: 108 pruebas dirigidas, 99 correctas y 9 omitidas por falta de Qt; el modelo real y el EXE se validan en GitHub. Las pruebas nuevas reproducen puntuaciones del diagnóstico mediante vectores controlados y documentos sintéticos: no prueban el temario real ni calibran la precisión global.

## v0.8.15 — BLOCK 08C FIX10A (visibilidad de Volver arriba)

Corrección exclusivamente de interfaz sobre FIX10. El botón lateral «Volver arriba» se oculta en el inicio de la pantalla incluso cuando existe recorrido vertical disponible. Se muestra si la página activa o una lista/tabla interior visible está desplazada verticalmente; se oculta al regresar al inicio, al cambiar a una sección sin desplazamiento o al ocultar la lista que lo necesitaba. No modifica filtros, selección, desplegables, datos, clasificación, QR ni dependencias. Se comprueba el estado de las barras principales mediante señales y el de las listas dinámicas visibles mediante una revisión periódica ligera (120 ms). Pruebas Qt de navegación añadidas/ampliadas, pendientes de ejecución en GitHub (Qt no disponible localmente).


## v0.8.16 — BLOCK 08C FIX10B

Corrección de la prueba Qt de «Volver arriba» tras el fallo de la compilación 113: la página de ensayo tiene una altura mínima explícita superior al viewport y espera a que Qt calcule ambos recorridos reales. Se comprueba visibilidad al desplazar la tabla y la página por separado, retorno manual, pulsación y cambio de apartado. No se altera la interfaz ni el motor de clasificación del FIX10A.
