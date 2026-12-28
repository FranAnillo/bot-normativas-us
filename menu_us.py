"""Menú privado de normativa. Los botones no envían preguntas al modelo."""
from html import escape
from pathlib import Path

from telegram import InlineKeyboardButton as Boton, InlineKeyboardMarkup as Teclado
from telegram.error import BadRequest, TelegramError

from base_datos import DATOS, FUENTES, aviso
from consultas import borrador
from ollama_us import presentar

IMAGEN = Path(__file__).with_name("bienvenida.jpg")
INICIO = ("<b>¿Qué necesitas consultar?</b>\n\n"
          "Elige un tema o escribe tu pregunta directamente. "
          "Por ejemplo, «¿Cuánto tardan en publicar las notas?»\n\n"
          "Orientación estudiantil independiente · " + DATOS["curso"] +
          "\nNo incluyas datos personales.")

# Las claves de navegación no dependen del orden del catálogo.
SECCIONES = {
    "notas": ("📊 Notas", [
        ("Publicación de notas", "¿Cuándo salen las notas?"),
        ("Revisión de notas provisionales", "¿Cómo reviso mi examen?"),
        ("Recurso contra una nota definitiva", "¿Cómo reclamo la nota definitiva?"),
        ("Matrícula de honor", "Matrícula de honor"),
        ("Proyecto docente", "Criterios de evaluación")]),
    "examen": ("📅 Exámenes", [
        ("Coincidencia de exámenes finales", "Me coinciden dos finales"),
        ("Cambio excepcional de fecha", "Otros cambios de fecha"),
        ("Calendario de exámenes y Delegación", "Calendario de exámenes"),
        ("Convocatorias por curso", "¿Cuántas convocatorias tengo?"),
        ("Convocatoria extraordinaria", "Convocatoria extraordinaria")]),
    "comp": ("🎓 Compensatoria", [
        ("Requisitos de compensación", "¿Cumplo los requisitos?"),
        ("Asignaturas excluidas de compensación", "¿Qué asignaturas se excluyen?"),
        ("Plazo de compensación", "¿Cuándo puedo solicitarla?")]),
    "mat": ("📚 Matrícula", [
        ("Límites de matrícula", "Mínimo y máximo de créditos"),
        ("Ampliación de matrícula", "Ampliar la matrícula"),
        ("Anulación de matrícula", "Anular la matrícula"),
        ("Reconocimiento de créditos", "Reconocer créditos")]),
    "perm": ("⏳ Permanencia", [
        ("Permanencia en primer curso", "Requisitos de primer curso"),
        ("Permanencia y convocatorias", "Límite de convocatorias"),
        ("Convocatorias de gracia", "Convocatorias de gracia")]),
    "tfe": ("📖 TFG y TFM", [
        ("Matrícula de TFG", "¿Cuándo matriculo el TFG?"),
        ("Depósito y evaluación del TFE", "Depósito, defensa y recurso"),
        ("Adjudicación de oficio en la ETSII", "Adjudicación de oficio · ETSII")]),
    "vida": ("🤝 Convivencia", [
        ("Mediación universitaria", "Mediación universitaria"),
        ("Plagio y fraude académico", "Plagio y fraude académico"),
        ("Nombre sentido en la US", "Nombre de uso común")]),
    "modelos": ("✍️ Escritos", [
        ("apelacion", "Apelar una nota definitiva"),
        ("coincidencia", "Solicitar cambio de examen")]),
}
FICHAS = {f["tema"]: f for f in DATOS["fichas"]}
FUENTE_CORTA = {"mat": "Matrícula y permanencia", "comp": "Compensación curricular",
                "eva": "Evaluación y calificación", "est": "Estatutos",
                "doc": "Actividades docentes", "tfg": "Trabajos fin de estudios",
                "ets": "Adjudicaciones ETSII", "conv": "Convivencia",
                "dis": "Régimen disciplinario", "nombre": "Nombre de uso común"}


def boton(texto, pagina):
    return Boton(texto, callback_data="us:" + pagina)


def pantalla(pagina):
    inicio = boton("🏠 Menú principal", "inicio")
    if pagina == "inicio":
        items = [boton(v[0], k) for k, v in SECCIONES.items()]
        filas = [items[i:i+2] for i in range(0, len(items), 2)]
        return INICIO, Teclado(filas + [[boton("🔗 Fuentes oficiales", "fuentes")]])
    if pagina == "fuentes":
        filas = [[Boton(FUENTE_CORTA.get(k, f["titulo"]), url=f["url"])]
                 for k, f in FUENTES.items()]
        return "<b>Fuentes oficiales</b>\nElige el documento que quieres abrir.", Teclado(filas + [[inicio]])
    clave, _, posicion = pagina.partition(".")
    if clave not in SECCIONES:
        return pantalla("inicio")
    titulo, opciones = SECCIONES[clave]
    if posicion not in {str(i) for i in range(len(opciones))}:
        filas = [[boton(etiqueta, f"{clave}.{i}")] for i, (_, etiqueta) in enumerate(opciones)]
        return f"<b>{titulo}</b>\nElige una consulta.", Teclado(filas + [[inicio]])
    tema, _ = opciones[int(posicion)]
    filas = []
    if aviso():
        cuerpo = escape(aviso())
    elif clave == "modelos":
        cuerpo = escape(borrador(tema))
    elif tema in FICHAS:
        ficha = FICHAS[tema]
        encabezado, resumen, norma, url = presentar(ficha, "").splitlines()
        cuerpo = f"<b>{escape(encabezado)}</b>\n\n{escape(resumen)}\n\n{escape(norma)}"
        filas.append([Boton("Abrir norma oficial ↗", url=url)])
        if tema in ("Recurso contra una nota definitiva", "Coincidencia de exámenes finales"):
            destino = "modelos.0" if clave == "notas" else "modelos.1"
            filas.append([boton("✍️ Ver modelo de escrito", destino)])
    else:
        cuerpo = "Ficha pendiente de revisión. Consulta las fuentes oficiales."
    filas.append([boton("‹ Volver", clave), inicio])
    return cuerpo, Teclado(filas)


async def bienvenida(mensaje, usuario):
    if mensaje.chat.type != "private":
        enlace = Boton("Abrir menú en privado", url=f"https://t.me/{usuario}?start=menu")
        await mensaje.reply_text("Elige un tema en privado o mencióname aquí con tu pregunta.",
                                 reply_markup=Teclado([[enlace]]), reply_to_message_id=mensaje.message_id)
        return
    cuerpo, teclas = pantalla("inicio")
    try:
        with IMAGEN.open("rb") as foto:
            await mensaje.reply_photo(photo=foto, caption=cuerpo, parse_mode="HTML", reply_markup=teclas)
    except (OSError, TelegramError):
        await mensaje.reply_text(cuerpo, parse_mode="HTML", reply_markup=teclas)


async def navegar(update, context):
    query = update.callback_query
    await query.answer()
    mensaje = query.message
    if not mensaje or mensaje.chat.type != "private" or not hasattr(mensaje, "photo"):
        return
    pagina = query.data[3:]
    if pagina == "abrir":
        await bienvenida(mensaje, context.bot.username)
        return
    cuerpo, teclas = pantalla(pagina)
    try:
        if mensaje.photo:
            await query.edit_message_caption(caption=cuerpo, parse_mode="HTML", reply_markup=teclas)
        else:
            await query.edit_message_text(text=cuerpo, parse_mode="HTML", reply_markup=teclas,
                                          disable_web_page_preview=True)
    except BadRequest as exc:
        if "message is not modified" not in str(exc).lower():
            raise
