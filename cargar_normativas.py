from base_datos import guardar_articulos_en_bd,limpiar_y_actualizar_contenido,eliminar_todos_los_registros

eliminar_todos_los_registros()
guardar_articulos_en_bd("Normativa Reguladora de la Evaluación y Calificación de las Asignaturas", "normativas_pdf/NORMATIVA_REGUL.pdf")
# Llama a esta función con el tema y la ruta del archivo PDF
guardar_articulos_en_bd("Reglamento General de Régimen Electoral", "normativas_pdf/rgreus_0.pdf")
# Llama a la función para limpiar y actualizar el contenido
limpiar_y_actualizar_contenido()