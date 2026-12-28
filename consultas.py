"""Interfaz compartida por el bot independiente y DeleBot."""
if __package__:
    from .base_datos import DATOS, FUENTES, aviso, responder, texto
else:
    from base_datos import DATOS, FUENTES, aviso, responder, texto


def borrador(tipo):
    if aviso():
        return aviso()
    if tipo == "apelacion":
        return ("Borrador de apelación · Calificación definitiva de asignatura ordinaria\n"
                "Presentación en Secretaría del centro dentro de siete días hábiles desde "
                "la publicación de la calificación definitiva. Para TFE consulta su regulación.\n\n"
                "Al tribunal de apelación de [asignatura]\n"
                "Yo, [nombre], estudiante de [titulación y centro], interpongo recurso de apelación "
                "contra la nota definitiva de [convocatoria], publicada el [fecha].\n"
                "Expongo [hechos y criterio de evaluación aplicable]. Adjunto [evidencias].\n"
                "Solicito que se revisen [apartados] de acuerdo con [criterio del proyecto docente] "
                "y se me comunique una resolución motivada.\n[Fecha y firma]\n"
                "Arts. 33–35 · " + FUENTES["eva"]["url"])
    if tipo == "coincidencia":
        return ("Borrador para finales coincidentes · Presenta en Secretaría con al menos dos meses "
                "de antelación. Si son cursos distintos, cambia el del curso superior.\n\n"
                "A la coordinación de [asignatura]\n"
                "Yo, [nombre], estudiante de [titulación], expongo que los exámenes finales de "
                "[asignatura y curso] y [asignatura y curso] coinciden el [fecha]. "
                "Adjunto los calendarios publicados. Solicito otra fecha para [asignatura].\n"
                "[Fecha y firma]\nArt. 17 · " + FUENTES["eva"]["url"])
    return "Usa /borrador apelacion o /borrador coincidencia. Completa los datos fuera de Telegram."


def consulta(comando, argumento):
    argumento = argumento.strip()
    if comando == "/borrador":
        return borrador(argumento.lower())
    if comando in ("/normativas", "/fuentes"):
        return "Consulta con /norma [código opcional] pregunta\n" + "\n".join(
            f'{k} · {v["titulo"]}' + ("\n" + v["url"] if comando == "/fuentes" else "")
            for k, v in FUENTES.items())
    partes = argumento.split(maxsplit=1)
    codigo = "todas"
    if partes and partes[0].lower() in FUENTES:
        codigo = partes[0].lower()
        argumento = partes[1] if len(partes) > 1 else ""
    if not argumento:
        return ("Ejemplo: /norma eva ¿Cuándo puedo revisar un examen?\n"
                "/normativas · /fuentes · /borrador\nNo envíes datos personales.")
    if comando == "/texto":
        return texto(argumento, codigo)
    return responder(argumento, codigo)
