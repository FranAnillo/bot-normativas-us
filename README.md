# Bot de orientación normativa · Universidad de Sevilla

Proyecto independiente para estudiantes y delegaciones. Curso 2026/27. Revisión documental del 28 de diciembre de 2026. Las 24 fichas son resúmenes orientativos. No resuelven expedientes individuales ni cubren todas las disposiciones de la US.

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

Pregunta directamente o usa /normativas y /normativa eva para filtrar. /normativa todas restablece la búsqueda. /fuentes lista enlaces. Los antiguos nombres de PDF dejan de ser argumentos válidos. El contenido histórico de normativas_pdf queda fuera del buscador y de la imagen.

- `mat` [Matrícula de Grado y Máster · BOUS 19/2026](https://www.us.es/bous-numeros/numero-19-30-de-junio-2026/resolucion-de-la-rectora-de-29-de-junio-de-2026-reguladora)
- `comp` [Compensación curricular · Acuerdo 5.1/CG 23-6-26](https://cat.us.es/sites/default/files/CAT/NORMATIVA%20MATRICULA/procedimiento-de-revision-extraordinaria.pdf)
- `eva` [Evaluación y calificación · BOUS 4/2025](https://www.us.es/sites/default/files/secretaria-general/bous/files/2025_04_02RSGNormativaConsolidadaEvaluacionAsignaturas2025.03.18_firmado.pdf)
- `est` [Estatutos · Decreto 98/2025](https://www.juntadeandalucia.es/boja/2025/508/BOJA25-508-00085-6229-01_00319829.pdf)
- `doc` [Actividades docentes · RGAD consolidado](https://www.us.es/sites/default/files/2019-05/RGAD_consolidado.pdf)
- `tfg` [Trabajos fin de estudios · BOUS 5/2017](https://www.us.es/sites/default/files/secretaria-general/normativa/files/bous-2017-09-27-Acuerdo4.1-CG-20-7-17.pdf)
- `ets` [ETSII · Adjudicación de oficio · 23/11/2026](https://www.informatica.us.es/docs/orgdocente/calendario-adjudicaciones-TFE.pdf)
- `conv` [Convivencia · BOUS 10/2022](https://www.us.es/sites/default/files/secretaria-general/normativa/files/bous-2022-11-16-Acuerdo2.4-CU-11-11-22-NormasConvivencia.pdf)
- `dis` [Régimen disciplinario · BOUS 10/2022](https://www.us.es/sites/default/files/secretaria-general/normativa/files/bous-2022-11-16-Acuerdo2.4-CU-11-11-22-RegDisciplinarioEstudiantes.pdf)

## Mantenimiento y texto completo opcional

1. Contrasta cada disposición con el [BOUS](https://www.us.es/bous) y [Secretaría General](https://www.us.es/laUS/secretaria-general/normativas). Busca modificaciones posteriores, disposiciones transitorias, instrucciones y normas del centro.
2. Ejecuta `python actualizar.py` en una red con acceso a los dominios oficiales. Compara huellas del texto extraído. La primera descarga y los cambios terminan con código distinto de cero para pedir revisión. Una URL antigua puede seguir funcionando aunque una nueva norma la sustituya.
3. Revisa manualmente los cambios, actualiza fuentes, fichas, pruebas y fechas en catalogo.json. Al cambiar de curso adapta también el control de curso en base_datos.py y los mensajes. Desde el 1 de julio de 2027 el bot deriva al portal hasta nueva revisión. Es una fecha interna, no una derogación.
4. Tras revisar ejecuta `python actualizar.py --aceptar`. Solo sustituye textos.local.json al completar todas las descargas. En Docker monta el fichero en /app/textos.local.json en modo de solo lectura. No publiques el índice.
5. Con el índice instalado, /texto palabras clave busca todas esas palabras en una página PDF o bloque HTML y muestra un fragmento de la primera coincidencia. Puede incluir índices o encabezados. Revisa siempre el enlace. La extracción no incluye OCR. Si no se instala, las fichas siguen operativas.

## Decisión técnica

La versión anterior usaba MiniLM y FAISS por PDF y por usuario, sin umbral de relevancia. Devolvía hasta diez artículos concatenados. El código importaba Transformers sin generar una síntesis. La instalación además incluía paquetes CUDA y dos paquetes de Telegram.

Para esta escala se priorizan respuestas revisables, referencias y funcionamiento en CPU. Python, python-telegram-bot, pypdf y JSON bastan para un piloto. La búsqueda por palabras no interpreta todos los sinónimos ni determina si se cumplen requisitos personales. Antes de ampliar el servicio, evaluar con preguntas anonimizadas de Delegación la fuente correcta en primer lugar, las abstenciones y los errores de plazo. Valorar búsqueda semántica multilingüe si falla la cobertura.
