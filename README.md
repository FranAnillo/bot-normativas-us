# Bot de orientación normativa · Universidad de Sevilla

Proyecto independiente para estudiantes y delegaciones. Curso 2026/27. Revisión documental del 28 de diciembre de 2026. Las 26 fichas son resúmenes orientativos. No resuelven expedientes individuales ni cubren todas las disposiciones de la US.

## Probar en local

La consulta de fichas solo necesita Python. Se recomienda 3.12.

```sh
python3 bot.py "¿Puedo pedir la compensatoria con tres convocatorias?"
python3 bot.py "¿Qué hago si me coinciden dos exámenes finales?"
```

Para Telegram, las pruebas y la descarga de textos:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
```

Configura TELEGRAM_BOT_TOKEN mediante el gestor de secretos o el entorno del proceso. Ejecuta `python bot.py`. En Docker, con la variable exportada:

```sh
docker build -t normativa-us .
docker run --rm -e TELEGRAM_BOT_TOKEN normativa-us
```

Usa un único proceso de polling por token. El bot no almacena consultas en una base de datos. Telegram procesa los mensajes. Evita compartir expedientes, DNI o documentación médica. Los filtros se guardan en memoria por usuario y se reinician al parar.

## Consultas y fuentes

En privado pregunta directamente o usa /normativas y /normativa eva para filtrar. /normativa todas restablece la búsqueda. /fuentes lista enlaces. Los antiguos nombres de PDF dejan de ser argumentos válidos. El contenido histórico de normativas_pdf queda fuera del buscador y de la imagen.

- `mat` [Matrícula de Grado y Máster · BOUS 19/2026](https://www.us.es/bous-numeros/numero-19-30-de-junio-2026/resolucion-de-la-rectora-de-29-de-junio-de-2026-reguladora)
- `comp` [Compensación curricular · Acuerdo 5.1/CG 23-6-26](https://cat.us.es/sites/default/files/CAT/NORMATIVA%20MATRICULA/procedimiento-de-revision-extraordinaria.pdf)
- `eva` [Evaluación y calificación · BOUS 4/2025](https://www.us.es/sites/default/files/secretaria-general/bous/files/2025_04_02RSGNormativaConsolidadaEvaluacionAsignaturas2025.03.18_firmado.pdf)
- `est` [Estatutos · Decreto 98/2025](https://www.juntadeandalucia.es/boja/2025/508/BOJA25-508-00085-6229-01_00319829.pdf)
- `doc` [Actividades docentes · RGAD consolidado](https://www.us.es/sites/default/files/2019-05/RGAD_consolidado.pdf)
- `tfg` [Trabajos fin de estudios · BOUS 5/2017](https://www.us.es/sites/default/files/secretaria-general/normativa/files/bous-2017-09-27-Acuerdo4.1-CG-20-7-17.pdf)
- `ets` [ETSII · Adjudicación de oficio · 23/11/2026](https://www.informatica.us.es/docs/orgdocente/calendario-adjudicaciones-TFE.pdf)
- `conv` [Convivencia · BOUS 10/2022](https://www.us.es/sites/default/files/secretaria-general/normativa/files/bous-2022-11-16-Acuerdo2.4-CU-11-11-22-NormasConvivencia.pdf)
- `dis` [Régimen disciplinario · BOUS 10/2022](https://www.us.es/sites/default/files/secretaria-general/normativa/files/bous-2022-11-16-Acuerdo2.4-CU-11-11-22-RegDisciplinarioEstudiantes.pdf)

- `nombre` [Nombre de uso común · BOUS 31/2026](https://www.us.es/sites/default/files/secretaria-general/bous/files/2026_31_01Acuerdo5.1CG2026.11.09_firmado.pdf)

## Versión 2 · Consultas compartidas con DeleBot

- `/norma eva ¿Cómo reviso mi nota?` aplica el filtro solo a esa pregunta. Sin código busca en todo el catálogo.
- `/borrador apelacion` y `/borrador coincidencia` generan plantillas con campos para completar fuera del chat. No envían solicitudes.
- En la copia local de DeleBot se han registrado /norma, /normativas, /fuentes, /texto y /borrador en src/dispatcher.py. Se mantiene la comprobación de grupos de src/main.py y la respuesta en el mismo hilo. En el bot independiente, los grupos requieren una mención explícita al usuario del bot o un comando dirigido como /ia@normativas_us_bot. No basta responder a un mensaje anterior. Las consultas en grupos no heredan filtros privados.
- Para sincronizar el núcleo tras cada revisión ejecuta `python instalar_delebot.py ../dele-bot` y reconstruye la imagen de DeleBot. En una instalación nueva registra las cinco rutas con el handler src.commands.normativa.handle. El sincronizador solo copia los módulos, el adaptador y el catálogo, sin modificar la configuración de Telegram ni la base de datos. El índice opcional se monta en /app/src/normativa_us/textos.local.json.
- Ejecuta `python -m unittest -v` en este repositorio y `python -m unittest -v test_normativa` en la copia de DeleBot antes de desplegar.

## Mantenimiento y texto completo opcional

1. Contrasta cada disposición con el [BOUS](https://www.us.es/bous) y [Secretaría General](https://www.us.es/laUS/secretaria-general/normativas). Busca modificaciones posteriores, disposiciones transitorias, instrucciones y normas del centro.
2. Ejecuta `python actualizar.py --panel` en una red con acceso a los dominios oficiales. Compara huellas del texto extraído. Abre revision.local.html para comparar los bloques y el último número del BOUS. El comando sin --panel solo verifica cambios en los textos y devuelve error si hay diferencias. Una URL antigua puede seguir funcionando aunque una nueva norma la sustituya.
3. Revisa manualmente los cambios, actualiza fuentes, fichas, pruebas y fechas en catalogo.json. Al cambiar de curso adapta también el control de curso en base_datos.py y los mensajes. Desde el 1 de julio de 2027 el bot deriva al portal hasta nueva revisión. Es una fecha interna, no una derogación.
4. Tras la revisión ejecuta el comando con la huella que aparece en el panel. revision.py comprueba que la instantánea y el catálogo siguen siendo los revisados antes de instalar textos.local.json. El informe y el índice son privados. El panel requiere un directorio con permisos de escritura. En Docker monta el fichero en /app/textos.local.json en modo de solo lectura. No publiques el índice.
5. Con el índice instalado, /texto palabras clave divide las páginas o bloques en pasajes solapados y puntúa con BM25 los que contienen al menos el 65 % de las palabras de búsqueda relevantes. Puede incluir índices o encabezados. Revisa siempre el enlace. La extracción no incluye OCR. Si no se instala, las fichas siguen operativas.

## Decisión técnica

La versión anterior usaba MiniLM y FAISS por PDF y por usuario, sin umbral de relevancia. Devolvía hasta diez artículos concatenados. El código importaba Transformers sin generar una síntesis. La instalación además incluía paquetes CUDA y dos paquetes de Telegram.

Para esta escala se priorizan respuestas revisables, referencias y funcionamiento en CPU. Python, python-telegram-bot, pypdf y JSON bastan para un piloto. La búsqueda por palabras no interpreta todos los sinónimos ni determina si se cumplen requisitos personales. Antes de ampliar el servicio, evaluar con preguntas anonimizadas de Delegación la fuente correcta en primer lugar, las abstenciones y los errores de plazo. La ruta opcional híbrida requiere instalar sentence-transformers con soporte para local_files_only y definir MODELO_LOCAL_US con la ruta absoluta de un modelo multilingüe de confianza ya instalado. Se combinan BM25 (65 %) y similitud de embeddings (35 %) en los doce mejores pasajes. No descarga modelos ni genera interpretaciones legales. Prueba la calidad del modelo antes de activarlo. El detector de boletines compara números durante la ejecución manual y no interpreta automáticamente derogaciones.

## Servicio independiente en Ubuntu con Ollama

Requiere systemd, sudo y Python 3.10 o posterior. El instalador comprueba Ollama en 127.0.0.1:11434 y selecciona por orden qwen2.5:1.5b, qwen3:4b o llama3.1:8b entre modelos locales. Para elegir otro modelo de chat instalado, antepón US_OLLAMA_MODEL con su etiqueta completa. No se modifican Ollama ni DeleBot.

Desde la raíz del proyecto, como usuario habitual:

```bash
python3 ollama_us.py --probar
bash instalar_servidor.sh
systemctl is-active normativas-us
```

El instalador solicita el token exclusivo sin eco y valida la identidad y ausencia de webhook. No reutilices el token de otro proceso de polling. Para rotarlo ejecuta `bash instalar_servidor.sh --nuevo-token`. systemd carga el secreto desde /etc/normativas-us/telegram. Se crea una versión aislada en /opt/normativas-us y se activa el servicio al arrancar. Para detenerlo usa `sudo systemctl disable --now normativas-us`.

Prueba en privado «¿Cómo reviso mi nota?» y en grupos «@normativas_us_bot ¿Cuánto tardan en publicar las notas?». El texto libre, /ia y /norma usan el mismo buscador. Para consultas frecuentes se elige directamente la ficha por intención. Si no se identifica una regla, Ollama selecciona una ficha. El modelo devuelve un identificador y el bot muestra el resumen y el enlace del catálogo. La selección puede ser incorrecta. Si el modelo no está disponible se intenta la búsqueda por palabras clave. El índice opcional de /texto se prepara por separado con el panel. Las actualizaciones conservan el índice activo si el catálogo no cambia. Si se ha revisado, instálalo en la versión activa con `sudo install -m 644 textos.local.json /opt/normativas-us/current/textos.local.json` después de cada despliegue. El servicio nativo comparte el localhost del servidor. El contenedor Docker aislado no comparte ese localhost.

## Menú visual en Telegram

En privado, /start y /menu presentan la imagen de bienvenida y los botones. También puedes escribir directamente. Los botones recorren las fichas del catálogo y enlazan con las fuentes sin consultar a Ollama. Los modelos de escritos se completan fuera del chat. Si falla el envío de la imagen, el menú sigue disponible en texto.

En grupos usa /menu@normativas_us_bot para abrir el menú privado. Las preguntas con mención siguen contestándose en el grupo. La imagen de bienvenida no sustituye al avatar de la cuenta.

Para actualizar desde la rama servidor/ollama-us ejecuta `git pull --ff-only && bash instalar_servidor.sh`. El instalador conserva el token anterior y ejecuta las pruebas antes de cambiar la versión activa.
