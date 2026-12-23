# AMF_RESOLVE

**Autor / Author:** Edu Pepillow · [@Edu_Pepillow](https://instagram.com/Edu_Pepillow)

Herramientas para llevar los AMF (ACES Metadata Files) de rodaje (Pomfort Livegrade, Silverstack…) o de Resolve a clips en DaVinci Resolve, replicando el look de set: CDL, LUT/LMT y secundarias (Hue vs Hue, etc.).

Tools to bring on-set AMFs (Livegrade, Silverstack…) or Resolve AMFs into DaVinci Resolve clips, keeping the on-set look: CDL, LUT/LMT and secondaries.

## Contenido / Contents

| Carpeta | Qué es |
|---|---|
| `src/AMF_Manager.py` | **AMF Manager** — app con GUI (EN/ES) para macOS y Windows |
| `lua/AutoLoadAMF.lua` | Script de Resolve que aplica CDL + LUT desde los AMF ([docs](docs/AutoLoadAMF.md)) |
| `setup.py` | Build macOS (py2app) |
| `.github/workflows/build.yml` | Build automático macOS + Windows |

## AMF Manager

Copia los `.amf` y sus `.clf` junto a los archivos originales de cámara (OCF) para poder usar **Color → Automatically Link AMF** en Resolve, y luego borra solo `.amf`/`.clf` (nunca toca los archivos de cámara).

Copies `.amf` and `.clf` files next to the camera originals (OCF) so Resolve's **Color → Automatically Link AMF** can pick them up, then deletes only `.amf`/`.clf` afterwards (camera files are never touched).

Flujo / Workflow:
1. Elige la carpeta de AMFs, la carpeta raíz de OCF y el nombre de carpeta donde están los originales de cámara.
2. **Copy AMFs to OCF**.
3. En Resolve: *Color → Automatically Link AMF → All Clips*.
4. **Delete AMFs from OCF**.

*Prefix match* (opcional): para AMFs de Livegrade con nombre truncado (p. ej. `A_0089C005.amf` → clip `A_0089C005_260728_155451_h1D10`). Renombra AMF/CLF y reescribe `clipName`/`file` en el XML.

## Descargas / Downloads

Los binarios se generan con GitHub Actions:

- **Releases**: al publicar un tag `vX.Y.Z` se adjuntan `AMF-Manager-macOS.zip` y `AMF-Manager-Windows.zip`.
- **Cada push**: pestaña *Actions* → último run → *Artifacts*.

### Primer arranque / First launch

- **macOS** (app sin firmar): clic derecho → *Abrir*, o `xattr -dr com.apple.quarantine "AMF Manager.app"`.
- **Windows**: SmartScreen puede avisar → *Más información → Ejecutar de todas formas*.

## Compilar en local / Build locally

```bash
pip install -r requirements-build.txt
python tools/make_icons.py          # genera .icns/.ico desde assets/logo.png (opcional)

# macOS
python setup.py py2app              # → dist/AMF Manager.app

# Windows
pyinstaller --noconfirm --onefile --windowed --name "AMF Manager" --icon assets/AMF_Manager.ico src/AMF_Manager.py
```

Ejecutar sin compilar / Run from source: `python3 src/AMF_Manager.py` (Python 3.8+ con tkinter).

## Icono / Icon

Coloca un PNG 1024×1024 con transparencia en `assets/logo.png`; el build genera `.icns` y `.ico`. Sin él, se compila con el icono por defecto.

## AutoLoadAMF.lua

Ver [docs/AutoLoadAMF.md](docs/AutoLoadAMF.md). Requiere además `two_nodes_empty.drx` en la raíz de la carpeta LUT de Resolve (añádelo a `lua/`).
