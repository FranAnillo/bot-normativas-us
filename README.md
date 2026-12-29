<p align="center">
  <a href="https://t.me/normativas_us_bot"><img src="https://raw.githubusercontent.com/FranAnillo/bot-normativas-us/81b2100bd5aa81294cd8219e240fa3ec0ea646db/bienvenida.jpg" alt="Normativas US · Bot de Telegram para estudiantes" width="600"></a>
</p>

# Normativas US

**[Abrir el bot en Telegram](https://t.me/normativas_us_bot) · [Guía de uso](https://github.com/FranAnillo/bot-normativas-us/wiki/Consultas) · [Fuentes oficiales](https://github.com/FranAnillo/bot-normativas-us/wiki/Fuentes)**

¿Te coinciden dos finales? ¿Quieres saber cuándo se publican las notas o cómo solicitar la compensación curricular? Normativas US te ayuda a encontrar el artículo que trata tu caso y a leerlo en el documento original de la Universidad de Sevilla.

Proyecto independiente para estudiantes y delegaciones. **Curso 2026/27 · 26 fichas · 10 fuentes**. Última revisión del catálogo el 28 de diciembre de 2026.

## Prueba una consulta

Abre [@normativas_us_bot](https://t.me/normativas_us_bot), pulsa **Iniciar** y pregunta en privado. Para probarlo en una versión anterior, antepón `/ia` a la pregunta.

> ¿Cuánto tiempo tiene un profesor para publicar las notas de un examen final?

En este caso interesa el **artículo 25**, que trata la publicación de calificaciones provisionales. Si la nota ya está publicada y quieres revisarla, pregunta por el **artículo 26**. Puedes comprobar ambos en la [normativa de evaluación y calificación](https://www.us.es/sites/default/files/secretaria-general/bous/files/2025_04_02RSGNormativaConsolidadaEvaluacionAsignaturas2025.03.18_firmado.pdf).

| Quiero… | Cómo hacerlo en la versión con menú |
| --- | --- |
| Explorar los ocho temas | Abre `/menu` en privado. |
| Consultar desde un grupo | Escribe `@normativas_us_bot ¿Qué hago si me coinciden dos finales?` |
| Buscar en una norma concreta | Prueba `/norma eva revisión de examen`. |
| Preparar un escrito | Usa `/borrador apelacion` o `/borrador coincidencia`. |
| Comprobar la referencia | Abre el enlace de la respuesta o envía `/fuentes`. |

**Antes de iniciar un trámite**, confirma el curso, el centro y el plazo en la fuente oficial. El calendario de adjudicación de TFE de la ETSII es específico de esa escuela. El bot puede elegir una ficha equivocada y no presenta solicitudes. Completa los escritos fuera del chat. Evita enviar DNI, expedientes y datos médicos.

## Cómo funciona

El menú abre fichas revisadas. Para preguntas abiertas, la versión de servidor aplica reglas a consultas frecuentes y puede pedir a un modelo local de Ollama que elija una ficha. El modelo devuelve un identificador. El programa obtiene el texto, el artículo y el enlace del catálogo. Si Ollama falla, se utiliza la búsqueda por palabras. Telegram sigue procesando los mensajes.

La búsqueda opcional `/texto` recupera pasajes de un índice de PDF y HTML mediante BM25. Requiere que alguien revise e instale el índice. La consulta de fichas funciona sin él.

## Ejecutar el proyecto

| Rama | Qué incluye |
| --- | --- |
| [`main`](https://github.com/FranAnillo/bot-normativas-us/tree/main) | Motor de consulta, bot básico, panel de revisión y adaptador para DeleBot. |
| [`servidor/ollama-us`](https://github.com/FranAnillo/bot-normativas-us/tree/servidor/ollama-us) | Versión independiente con menú visual, menciones en grupos, selección con Ollama e instalador para Ubuntu. |

Para probar el motor sin token ni conexión a Telegram, usa Python 3.12 y ejecuta estos comandos. La consulta de terminal utiliza la búsqueda por palabras.

```bash
git clone --depth 1 --filter=blob:none --sparse --branch servidor/ollama-us https://github.com/FranAnillo/bot-normativas-us.git
cd bot-normativas-us
python3 bot.py "¿Qué requisitos tiene la compensatoria?"
```

<details>
<summary><strong>Desarrollo, pruebas y despliegue</strong></summary>

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
```

Para iniciar Telegram de forma manual, proporciona `TELEGRAM_BOT_TOKEN` desde el entorno del proceso y ejecuta `python bot.py`. Usa un token propio y un único proceso de polling. No guardes el token en el código ni lo publiques en incidencias.

**Ubuntu con systemd.** Desde la rama `servidor/ollama-us`, con un modelo de chat instalado en Ollama en `127.0.0.1:11434`, ejecuta como usuario habitual con sudo:

```bash
python3 ollama_us.py --probar
bash instalar_servidor.sh
systemctl is-active normativas-us
```

El instalador solicita el token sin mostrarlo, ejecuta las pruebas e instala el servicio independiente. Para elegir otro modelo local, exporta `US_OLLAMA_MODEL` antes de instalar. Para rotar la credencial usa `bash instalar_servidor.sh --nuevo-token`. Para detener el servicio ejecuta `sudo systemctl disable --now normativas-us`.

**Docker.** Con el token exportado, ejecuta `docker build -t normativa-us .` y `docker run --rm -e TELEGRAM_BOT_TOKEN normativa-us`. El contenedor aislado no comparte el localhost del servidor. Para usar Ollama en el mismo equipo, la opción documentada es el servicio nativo.

**DeleBot.** El adaptador es opcional. En una copia compatible, `python instalar_delebot.py ../dele-bot` copia el motor y el adaptador. Registra las rutas de consulta en el dispatcher de DeleBot y prueba la integración antes de reconstruir su imagen.

</details>

<details>
<summary><strong>Revisar el catálogo y actualizar el índice documental</strong></summary>

1. Contrasta los documentos con el [BOUS](https://www.us.es/bous-numeros), [Secretaría General](https://www.us.es/laUS/secretaria-general/normativas) y las instrucciones de cada centro.
2. En un directorio con permisos de escritura, ejecuta `python actualizar.py --panel`. Abre `revision.local.html` para comparar el texto y comprobar el número del último boletín. Un enlace que sigue funcionando puede apuntar a una disposición sustituida.
3. Revisa las diferencias, actualiza `catalogo.json`, las reglas, el menú y las pruebas que correspondan. Regenera el panel si cambia el catálogo. La fecha interna de revisión del 1 de julio de 2027 no indica una derogación.
4. Ejecuta el comando con la huella que muestra el panel. `revision.py` verifica la descarga y el catálogo antes de instalar `textos.local.json`. Mantén los archivos de revisión y el índice fuera de Git.
5. Para el servicio nativo, copia el índice aprobado con `sudo install -m 644 textos.local.json /opt/normativas-us/current/textos.local.json`. En Docker monta el fichero de solo lectura en `/app/textos.local.json`.

El índice no aplica OCR. La búsqueda híbrida opcional requiere instalar `sentence-transformers` y configurar `MODELO_LOCAL_US` con la ruta a un modelo local. Esta opción es independiente de Ollama.

</details>

## Ayuda a mejorar las respuestas

[Abre una incidencia](https://github.com/FranAnillo/bot-normativas-us/issues/new) con la pregunta anonimizada, el resultado que esperabas y la referencia oficial. Las incidencias son públicas.

[Wiki del proyecto](https://github.com/FranAnillo/bot-normativas-us/wiki) · [Francisco José Anillo Carrasco](https://frananillo.github.io/MyPersonalPage/#proyectos)
