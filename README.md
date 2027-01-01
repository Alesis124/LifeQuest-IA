# LifeQuest IA

Este repositorio distribuye los datos opcionales del asistente de [LifeQuest](https://github.com/Alesis124/LifeQuest). La aplicación de Android 1.0 y posteriores compatibles los leen desde [Releases](https://github.com/Alesis124/LifeQuest-IA/releases). El teléfono puede descargarlos sin cuenta de GitHub. Después, el asistente funciona sin conexión.

## En el móvil

Abre el icono de destellos. Pulsa **Descargar IA** la primera vez. Si ya tienes el modelo, entra en **⋮ → Gestionar modelo → Buscar actualizaciones** y pulsa **Actualizar IA**. Al cambiar únicamente las expresiones, el móvil descarga solo el lenguaje.

| Paquete inicial | Qué contiene | Descarga |
| --- | --- | ---: |
| ia40-datos-v1 | Modelo semántico, diccionario y recursos compatibles con el motor 41 | 98.442.271 bytes |
| ia-lenguaje-v44 | 3.012 expresiones de tareas y 425 giros de conversación | 194.450 bytes |

Los números de los dos paquetes son independientes. El nombre histórico del ZIP se conserva para reconocer instalaciones anteriores. El motor y la interfaz se actualizan con la aplicación. Los archivos de lenguaje contienen texto y categorías. Las conversaciones, las tareas y las expresiones personales se quedan fuera de este repositorio.

## Publicar una mejora de lenguaje

1. Edita [ia/lenguaje.json](ia/lenguaje.json) en UTF-8. En `acciones`, cada grupo relaciona frases con acciones en infinitivo. Por ejemplo, «abrir las ventanas para ventilar» equivale a «ventilar la casa». En `giros`, cada entrada tiene una categoría y una explicación.
2. Conserva el formato 1. Escribe frases literales, sin patrones de código. Las categorías que cambian el análisis son `duda`, `condición`, `exclusión` y `excluir lo siguiente`. Las demás sirven como glosario. Evita duplicados que solo cambien mayúsculas o tildes. El JSON compacto admite hasta 1.500.000 bytes. El diccionario personal no utiliza ese archivo.
3. Comprueba el cambio con Python 3.11 o posterior desde la raíz. Estos comandos solo trabajan en local.

```powershell
py -3.13 scripts/publicar_lenguaje.py --salida dist/lenguaje.json
py -3.13 -m unittest discover -s scripts/tests
```

4. Sube el archivo fuente a la rama `master` de **LifeQuest-IA**.

```powershell
git add -- ia/lenguaje.json
git commit -m "Amplía las expresiones del asistente"
git push origin master
```

[GitHub Actions](https://github.com/Alesis124/LifeQuest-IA/actions) comprueba las entradas y publica la siguiente revisión si cambia el contenido. Un cambio de formato sin efecto en el JSON compacto conserva la revisión. Los archivos publicados llevan el SHA-256 en el nombre. No sustituyas los adjuntos de una versión ya publicada. Para corregir una expresión, guarda otro cambio en el archivo fuente.

En el primer envío, el flujo copia el ZIP v1 de la publicación pública original y comprueba su tamaño y SHA-256 antes de publicarlo aquí. Después genera el lenguaje 44. En adelante reutiliza la copia de este repositorio. La publicación inicial de la app sigue disponible para móviles antiguos. El flujo requiere GitHub Actions habilitado y permiso de escritura de contenidos. Usa el token temporal del flujo. Nunca guardes credenciales en el repositorio.

Si la publicación se interrumpe, revisa el resultado en Actions. Si el error fue temporal, ejecuta de nuevo **Publicar lenguaje de LifeQuest** sobre `master`. Si quedó un borrador incompleto, revísalo antes de reintentar. Una publicación estable ya verificada se reutiliza.

## Cambiar los pesos

Hazlo solo si cambian los datos del modelo manteniendo la compatibilidad con el motor 41. Conserva los nombres de los ficheros, el formato, las dimensiones y las [atribuciones](modelo/licencias/LEEME.txt). No cambies el índice v1. Prepara una carpeta de salida nueva y usa una revisión de datos creciente. El siguiente ejemplo genera y verifica la revisión 2 sin publicarla.

```powershell
py -3.13 scripts/pack_model.py datos dist/v2 --revision 2
.\scripts\publicar-modelo.ps1 -Revision 2 -Archivo .\dist\v2\LifeQuest-IA41-datos-v2.zip -WhatIf
```

Prueba los datos con el motor en la aplicación. Para publicar la revisión validada, ejecuta el segundo comando sin `-WhatIf` con GitHub CLI autenticado. La revisión de pesos se sube junto con `paquete.json`. El ZIP debe quedar por debajo de 100.000.000 bytes. Para mantener también la primera descarga conjunta por debajo de esa cifra, reserva espacio para el JSON.

## Licencia

El código y los archivos de lenguaje propios de este repositorio se publican bajo la [licencia MIT](LICENSE).

Los datos del modelo que se descargan desde Releases no quedan cubiertos por esa licencia. Conservan las suyas:

- Diccionario derivado de Wikcionario: CC BY-SA 4.0.
- Modelo `paraphrase-multilingual-MiniLM-L12-v2` y su vocabulario: Apache 2.0.

Las atribuciones completas están en [modelo/licencias/LEEME.txt](modelo/licencias/LEEME.txt).