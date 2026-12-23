# AutoLoadAMF

**Autor:** Edu Pepillow · [@Edu_Pepillow](https://instagram.com/Edu_Pepillow)

Script para DaVinci Resolve que carga automáticamente archivos AMF (ACES Metadata File, SMPTE S-2019-001) en los clips de un timeline, aplicando el CDL y la LUT de cada clip de forma automática.

---

## Contenido del paquete

```
AutoLoadAMF.lua        — Script principal
two_nodes_empty.drx    — Plantilla de grade con dos nodos vacíos
README.md              — Este archivo
```

---

## Requisitos

- DaVinci Resolve Studio 18.5 o superior (probado en 20.2.0.13)
- Proyecto en modo **ACEScc** o **ACEScct** (Color Science en Project Settings)
- Los archivos `.cube` del proyecto instalados en la carpeta LUT de Resolve
- Los archivos `.amf` y sus `.clf` asociados en una carpeta accesible

---

## Instalación

### 1. Instalar el script

Copia `AutoLoadAMF.lua` a la carpeta de scripts de Resolve:

**Windows:**
```
%APPDATA%\Blackmagic Design\DaVinci Resolve\Support\Fusion\Scripts\Utility\
```

**macOS:**
```
~/Library/Application Support/Blackmagic Design/DaVinci Resolve/Fusion/Scripts/Utility/
```

### 2. Instalar la plantilla DRX

Copia `two_nodes_empty.drx` a la raíz de la carpeta LUT de Resolve:

**Windows:**
```
C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\LUT\
```

**macOS:**
```
/Library/Application Support/Blackmagic Design/DaVinci Resolve/LUT/
```

> **Importante:** El archivo debe llamarse exactamente `two_nodes_empty.drx`.

### 3. Instalar el .cube del proyecto

Copia el archivo `.cube` del proyecto en cualquier subcarpeta dentro de la carpeta LUT de Resolve. El script lo encontrará automáticamente por nombre.

El nombre del `.cube` debe coincidir con el nombre del `.clf` referenciado en los AMFs, cambiando solo la extensión:
```
V1.clf  →  V1.cube
LMT Kodak 2383.clf  →  LMT Kodak 2383.cube
```

---

## Estructura de archivos AMF

Los AMFs deben seguir la nomenclatura estándar. El script reconoce:

- AMFs exportados por DaVinci Resolve: `Proyecto_Timeline_ClipName_N.amf`
- AMFs de Silverstack o Livegrade: `ClipName.amf`
- Cualquier AMF con `<aces:clipName>` en el XML

El `.clf` asociado debe estar en la **misma carpeta** que el AMF.

---

## Uso

1. Abre el proyecto en DaVinci Resolve con el timeline activo que quieras procesar.
2. Ve a **Workspace → Scripts → Utility → AutoLoadAMF**.
3. Selecciona la carpeta donde están los archivos `.amf` cuando el selector aparezca.
4. El script procesará todos los clips del timeline activo que tengan un AMF correspondiente.

La carpeta de AMFs se recuerda entre sesiones. La próxima ejecución arrancará directamente sin preguntar.

---

## Qué hace el script por cada clip

1. Lee el XML del AMF y extrae el nombre del clip (`<aces:clipName>`)
2. Aplica la plantilla `two_nodes_empty.drx` → crea dos nodos vacíos en el grade
3. Aplica el CDL (Slope / Offset / Power / Saturation) en el **nodo 1**
4. Aplica el `.cube` en el **nodo 2** (buscado automáticamente en las carpetas LUT de Resolve)

> El IDT y el ODT **no se tocan** — se configuran globalmente en Project Settings → Color Management.

---

## Comportamiento con clips que ya tienen grade

Por defecto (`overwrite_existing = false`) el script **salta** cualquier clip que ya tenga más de un nodo o una LUT asignada, para proteger el trabajo del colorista.

Para reaplicar el AMF a clips que ya tienen grade, cambia esta línea en el script:

```lua
overwrite_existing = false,   -- cámbialo a true
```

---

## Configuración avanzada

Al principio del script hay un bloque `CONFIG` con opciones editables:

```lua
local CONFIG = {
    amf_folder         = "",    -- ruta fija de AMFs (vacío = pide al ejecutar)
    cdl_node           = 1,     -- nodo donde va el CDL
    lut_node           = 2,     -- nodo donde va la LUT
    overwrite_existing = false, -- true = sobreescribe grades existentes
    verbose            = true,  -- false = solo errores y advertencias en consola
}
```

---

## Solución de problemas

**"No se encontró two_nodes_empty.drx"**
El archivo DRX no está en la carpeta correcta o tiene un nombre diferente.
Verifica que está exactamente en la raíz de la carpeta LUT de Resolve con ese nombre exacto.

**"⚠ LUT no encontrada: V1.cube"**
El archivo `.cube` no está instalado en ninguna subcarpeta de la carpeta LUT de Resolve,
o el nombre no coincide con el CLF referenciado en el AMF.

**"Sin AMF para 'nombre_clip'"**
No hay ningún AMF en la carpeta seleccionada cuyo `<aces:clipName>` coincida
con el nombre de ese clip. Verifica que los AMFs corresponden a los clips del timeline activo.

**SetCDL falla en clips con grade existente**
Activa `overwrite_existing = true` en CONFIG o borra el grade del clip manualmente antes de ejecutar.

---

## Limitaciones conocidas

La API de scripting de DaVinci Resolve (a fecha de mayo 2026) no expone `SetAMF()` ni permite asignar un AMF directamente a un clip por ruta. Este script es la mejor aproximación posible con la API disponible: aplica el CDL y el LUT del AMF en nodos separados replicando la estructura que Resolve crearía al aplicar el AMF manualmente.

Cuando Blackmagic implemente `SetAMF()` en la API (feature request activa en el foro oficial), este script podrá actualizarse para usar esa vía directa.

---

## Compatibilidad

| Sistema | Versión Resolve | Estado |
|---------|----------------|--------|
| Windows 10/11 | 18.5 – 20.2 | ✓ Probado |
| macOS | 18.5 – 20.2 | ✓ Compatible (no probado en producción) |
| Linux | 18.5+ | ✓ Compatible (no probado) |

