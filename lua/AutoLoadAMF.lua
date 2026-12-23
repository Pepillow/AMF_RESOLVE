--[[
    AutoLoadAMF.lua  v6.0
    =====================
    Autor: Edu Pepillow  @Edu_Pepillow
    =====================
    Script para DaVinci Resolve 18.5+ (probado en 20.2.0.13)

    Lee archivos AMF (ACES Metadata File, SMPTE S-2019-001) y aplica
    su contenido a los clips del timeline activo:

      1. graph:ApplyGradeFromDRX()  →  estructura de 2 nodos desde plantilla
      2. clip:SetCDL()              →  CDL en nodo 1 (por clip)
      3. clip:SetLUT()              →  LUT .cube en nodo 2 (buscada automáticamente)

    REQUISITO PREVIO:
      Exporta un PowerGrade con exactamente DOS nodos vacíos en serie desde
      la galería de Resolve y guárdalo como:
        Windows: C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\LUT\two_nodes_empty.drx
        macOS:   /Library/Application Support/Blackmagic Design/DaVinci Resolve/LUT/two_nodes_empty.drx

    MATCH AMF → CLIP (en orden de prioridad):
      1. <aces:clipName> del XML del AMF
      2. <aces:file> del XML (solo si no hay <aces:sequence>)
      3. Nombre del archivo AMF sin extensión (fallback)

    INSTALACIÓN DEL SCRIPT:
      Windows: %APPDATA%\Blackmagic Design\DaVinci Resolve\Support\Fusion\Scripts\Utility\
      macOS:   ~/Library/Application Support/Blackmagic Design/DaVinci Resolve/Fusion/Scripts/Utility/

    USO:
      Workspace → Scripts → Utility → AutoLoadAMF
      Al ejecutarse pide la carpeta de AMFs (la recuerda entre sesiones).
      La LUT se busca automáticamente en todas las carpetas LUT de Resolve.
--]]

-- ============================================================
-- CONFIGURACIÓN
-- ============================================================

local CONFIG = {
    -- Carpeta de AMFs: se elige con selector al ejecutar.
    -- Deja "" para que pregunte siempre, o pon una ruta fija.
    amf_folder = "",

    -- Nodo donde se aplica el CDL (dentro del grade del clip)
    cdl_node = 1,

    -- Nodo donde se aplica la LUT (dentro del grade del clip)
    lut_node = 2,

    -- false → salta clips que ya tienen más de 1 nodo o LUT asignada
    -- true  → sobreescribe el grade existente
    overwrite_existing = false,

    -- true → log detallado en consola
    verbose = true,
}

-- Nombre del DRX de plantilla con dos nodos vacíos.
-- Debe estar en la raíz de la carpeta LUT de Resolve.
local DRX_NAME = "two_nodes_empty.drx"

-- ============================================================
-- CONSTANTES DE SISTEMA
-- ============================================================

local IS_WINDOWS = package.config:sub(1, 1) == "\\"

-- Carpetas raíz de LUTs de Resolve según SO
local LUT_ROOTS
if IS_WINDOWS then
    LUT_ROOTS = {
        "C:\\ProgramData\\Blackmagic Design\\DaVinci Resolve\\Support\\LUT",
        (os.getenv("APPDATA") or "") .. "\\Blackmagic Design\\DaVinci Resolve\\Support\\LUT",
    }
else
    LUT_ROOTS = {
        "/Library/Application Support/Blackmagic Design/DaVinci Resolve/LUT",
        (os.getenv("HOME") or "") .. "/Library/Application Support/Blackmagic Design/DaVinci Resolve/LUT",
        "/opt/resolve/LUT",
    }
end

local SEP = IS_WINDOWS and "\\" or "/"

-- Archivo de preferencias (última carpeta AMF usada)
local PREFS_FILE = (debug.getinfo(1, "S").source or ""):match("^@(.+)$")
PREFS_FILE = PREFS_FILE
    and (PREFS_FILE:match("^(.*)[/\\][^/\\]+$") or ".") .. SEP .. "AutoLoadAMF_prefs.txt"
    or nil

-- ============================================================
-- UTILIDADES BÁSICAS
-- ============================================================

local function log(msg, level)
    level = level or "INFO"
    if CONFIG.verbose or level == "ERROR" or level == "WARN" then
        print(string.format("[AutoLoadAMF][%s] %s", level, msg))
    end
end

local function trim(s)
    return (s or ""):gsub("^%s*(.-)%s*$", "%1")
end

local function strip_extension(s)
    return (s or ""):match("^(.+)%.[^%.]+$") or (s or "")
end

local function basename(path)
    return (path or ""):match("([^/\\]+)$") or (path or "")
end

local function file_extension(s)
    local ext = (s or ""):match("(%.[^%.]+)$")
    return ext and ext:lower() or ""
end

local function read_file(path)
    local f = io.open(path, "r")
    if not f then return nil end
    local data = f:read("*all")
    f:close()
    return data
end

local VIDEO_EXTENSIONS = {
    [".mxf"]=true, [".mov"]=true, [".mp4"]=true, [".r3d"]=true,
    [".braw"]=true, [".ari"]=true, [".arx"]=true, [".dpx"]=true,
    [".exr"]=true,  [".tif"]=true, [".tiff"]=true,[".dng"]=true,
    [".mts"]=true,  [".mkv"]=true,
}

-- ============================================================
-- PREFERENCIAS
-- ============================================================

local function prefs_load()
    if not PREFS_FILE then return {} end
    local f = io.open(PREFS_FILE, "r")
    if not f then return {} end
    local t = {}
    for line in f:lines() do
        local k, v = line:match("^([^=]+)=(.*)$")
        if k then t[trim(k)] = trim(v) end
    end
    f:close()
    return t
end

local function prefs_save(t)
    if not PREFS_FILE then return end
    local f = io.open(PREFS_FILE, "w")
    if not f then return end
    for k, v in pairs(t) do
        f:write(string.format("%s=%s\n", k, tostring(v)))
    end
    f:close()
end

-- ============================================================
-- LOCALIZAR DRX DE PLANTILLA
-- ============================================================

local function find_drx()
    for _, root in ipairs(LUT_ROOTS) do
        local path = root .. SEP .. DRX_NAME
        local f = io.open(path, "r")
        if f then f:close() return path end
    end
    return nil
end

-- ============================================================
-- PARSER XML MÍNIMO PARA AMF
-- ============================================================

-- Extrae texto de la primera <ns:tag> o <tag>
local function xml_text(xml, tag)
    local v = xml:match("<[^:>]+:" .. tag .. "[^>]*>%s*([^<]+)%s*</")
    if not v then v = xml:match("<" .. tag .. "[^>]*>%s*([^<]+)%s*</") end
    return v and trim(v) or nil
end

-- True si el AMF contiene <aces:sequence> (clip de secuencia de frames)
local function xml_has_sequence(xml)
    return xml:find("<[^:>]*:?sequence[^>]*>") ~= nil
end

-- Extrae la clave de match del AMF (clipName > file > nombre de archivo)
local function amf_key(xml, filename_no_ext)
    if xml then
        local cn = xml_text(xml, "clipName")
        if cn and cn ~= "" then return strip_extension(cn):lower() end
        if not xml_has_sequence(xml) then
            local ff = xml_text(xml, "file")
            if ff and ff ~= "" then return strip_extension(ff):lower() end
        end
    end
    return filename_no_ext:lower()
end

-- Extrae el CDL del AMF → tabla {slope, offset, power, saturation} o nil
local function parse_cdl(xml)
    local slope = xml_text(xml, "Slope")
    if not slope then return nil end
    return {
        slope      = slope,
        offset     = xml_text(xml, "Offset") or "1 1 1",
        power      = xml_text(xml, "Power")  or "1 1 1",
        saturation = xml_text(xml, "Saturation") or "1",
    }
end

-- Extrae el nombre del primer CLF referenciado en <lookTransform>
local function parse_clf_name(xml)
    for block in xml:gmatch("<[^:>]*:?lookTransform[^>]*>(.-)</%s*[^:>]*:?lookTransform>") do
        local f = block:match("<[^:>]*:?file[^>]*>%s*([^<]+)%s*</")
        if f then
            f = trim(f)
            if f:lower():match("%.clf$") then return basename(f) end
        end
    end
    return nil
end

-- ============================================================
-- BÚSQUEDA AUTOMÁTICA DE LUT EN CARPETAS DE RESOLVE
-- ============================================================
-- Prueba SetLUT con el nombre solo y con cada subcarpeta de primer nivel.
-- Resolve verifica si el archivo existe — no necesitamos acceder al disco.
-- Devuelve la ruta relativa que funcionó, o nil.

local function find_lut_path(cube_name, clip, node_index)
    -- Intento 1: solo nombre (LUT en raíz)
    if clip:SetLUT(node_index, cube_name) then
        return cube_name
    end

    -- Intento 2: subcarpetas de primer nivel via dir /B
    for _, root in ipairs(LUT_ROOTS) do
        local cmd = IS_WINDOWS
            and string.format('dir /B "%s" 2>nul', root)
            or  string.format('ls "%s" 2>/dev/null', root)

        local h = io.popen(cmd)
        if h then
            for entry in h:lines() do
                entry = trim(entry)
                if entry ~= "" then
                    local candidate = entry .. SEP .. cube_name
                    if clip:SetLUT(node_index, candidate) then
                        h:close()
                        return candidate
                    end
                end
            end
            h:close()
        end
    end

    return nil
end

-- ============================================================
-- INDEXADO DE ARCHIVOS AMF
-- ============================================================
-- Devuelve: { [clave_lowercase] = { path, cdl, cube_name } }

local function scan_amf_folder(folder)
    local index = {}
    local total, by_xml, by_file = 0, 0, 0

    local cmd = IS_WINDOWS
        and string.format('dir /B /S "%s\\*.amf" 2>nul', folder)
        or  string.format('find "%s" -type f -iname "*.amf" 2>/dev/null', folder)

    local handle = io.popen(cmd)
    if not handle then
        log("No se pudo escanear: " .. folder, "ERROR")
        return index
    end

    for line in handle:lines() do
        line = trim(line)
        if line == "" then goto continue end
        total = total + 1

        local bname  = basename(line)
        local xml    = read_file(line)
        local key    = amf_key(xml, strip_extension(bname))
        local cdl    = xml and parse_cdl(xml) or nil
        local clf    = xml and parse_clf_name(xml) or nil
        local cube   = clf and (strip_extension(clf) .. ".cube") or nil

        local from_xml = xml and xml_text(xml, "clipName") ~= nil
        if from_xml then by_xml = by_xml + 1 else by_file = by_file + 1 end

        if index[key] then
            log(string.format("  COLISIÓN '%s' — sobreescribiendo", key), "WARN")
        end

        index[key] = { path = line, cdl = cdl, cube_name = cube }

        log(string.format("  [%s] '%s'  CDL:%s  CLF:%s  ← %s",
            from_xml and "xml" or "file",
            key,
            cdl and "✓" or "—",
            cube or "—",
            bname))

        ::continue::
    end

    handle:close()
    log(string.format("AMFs indexados: %d  (xml:%d  file:%d)", total, by_xml, by_file))
    return index
end

-- ============================================================
-- APLICAR AMF A UN TIMELINE ITEM
-- ============================================================
-- Retorna: "applied" | "skipped" | "not_found" | "error"

local function apply_to_clip(clip, amf_index, drx_path)
    -- Obtener ruta del archivo fuente
    local mp = clip:GetMediaPoolItem()
    if not mp then return "skipped" end
    local props = mp:GetClipProperty()
    if not props then return "error" end
    local fp = trim(props["File Path"] or "")
    if fp == "" then return "skipped" end

    -- Filtrar por extensión de video
    if not VIDEO_EXTENSIONS[file_extension(fp)] then return "skipped" end

    -- Buscar AMF correspondiente
    local key   = strip_extension(basename(fp)):lower()
    local entry = amf_index[key]
    if not entry then
        log(string.format("  Sin AMF para '%s'", key), "WARN")
        return "not_found"
    end

    -- Verificar si ya tiene grade (salvo overwrite)
    if not CONFIG.overwrite_existing then
        local ng_check = clip:GetNodeGraph()
        if ng_check and ng_check:GetNumNodes() > 1 then
            log(string.format("  Ya tiene grade (%d nodos), saltando: %s",
                ng_check:GetNumNodes(), basename(fp)))
            return "skipped"
        end
        local existing = clip:GetLUT(1)
        if existing and existing ~= "" then
            log(string.format("  Ya tiene LUT ('%s'), saltando: %s",
                existing, basename(fp)))
            return "skipped"
        end
    end

    -- 1. Aplicar plantilla DRX → 2 nodos vacíos
    local ng = clip:GetNodeGraph()
    if not ng then
        log(string.format("  Sin NodeGraph: %s", key), "ERROR")
        return "error"
    end
    if not ng:ApplyGradeFromDRX(drx_path, 0) then
        log(string.format("  ✗ ApplyGradeFromDRX falló: %s", key), "ERROR")
        return "error"
    end

    -- 2. CDL en nodo 1
    if entry.cdl then
        local c = entry.cdl
        if not clip:SetCDL({
            NodeIndex  = tostring(CONFIG.cdl_node),
            Slope      = c.slope,
            Offset     = c.offset,
            Power      = c.power,
            Saturation = c.saturation,
        }) then
            log(string.format("  ✗ SetCDL falló: %s", key), "ERROR")
            return "error"
        end
        log(string.format("  ✓ CDL [%s]  S:%s  O:%s  P:%s  Sat:%s",
            key, c.slope, c.offset, c.power, c.saturation))
    end

    -- 3. LUT en nodo 2 — búsqueda automática
    if entry.cube_name then
        local lut_path = find_lut_path(entry.cube_name, clip, CONFIG.lut_node)
        if lut_path then
            log(string.format("  ✓ LUT [%s]  %s", key, lut_path))
        else
            log(string.format("  ⚠ LUT no encontrada: '%s'", entry.cube_name), "WARN")
            log("    Verifica que el .cube está en una carpeta LUT de Resolve.", "WARN")
        end
    end

    return "applied"
end

-- ============================================================
-- PROCESAR TIMELINE ACTIVO
-- ============================================================

local function process_timeline(tl, amf_index, drx_path)
    local tracks = tl:GetTrackCount("video")
    log(string.format("Timeline: '%s'  |  Pistas de video: %d", tl:GetName(), tracks))

    local stats = {}
    local seen  = {}
    local function tally(r) stats[r] = (stats[r] or 0) + 1 end

    for t = 1, tracks do
        local clips = tl:GetItemListInTrack("video", t)
        if clips then
            for _, clip in ipairs(clips) do
                local mp = clip:GetMediaPoolItem()
                if mp then
                    -- Deduplicar: mismo archivo puede aparecer en varias pistas
                    local p  = mp:GetClipProperty()
                    local id = trim(p and p["File Path"] or "") .. "|" .. trim(mp:GetName() or "")
                    if not seen[id] then
                        seen[id] = true
                        tally(apply_to_clip(clip, amf_index, drx_path))
                    end
                end
            end
        end
    end
    return stats
end

-- ============================================================
-- MAIN
-- ============================================================

local function main()
    log("=== AutoLoadAMF v6.0 ===")
    log(string.format("CDL→nodo %d  |  LUT→nodo %d  |  Sobreescribir: %s",
        CONFIG.cdl_node, CONFIG.lut_node, tostring(CONFIG.overwrite_existing)))

    -- Comprobar entorno Resolve
    if not resolve then
        log("Ejecuta desde DaVinci Resolve (Workspace → Scripts).", "ERROR")
        return
    end

    -- Proyecto activo
    local cur_project = project or (function()
        local pm = resolve:GetProjectManager()
        return pm and pm:GetCurrentProject()
    end)()
    if not cur_project then log("Sin proyecto abierto.", "ERROR") return end
    log(string.format("Proyecto: %s", cur_project:GetName()))

    -- Timeline activo
    local cur_timeline = timeline or cur_project:GetCurrentTimeline()
    if not cur_timeline then log("Sin timeline activo.", "ERROR") return end

    -- Refrescar lista de LUTs conocidos por Resolve
    cur_project:RefreshLUTList()

    -- Verificar plantilla DRX
    local drx_path = find_drx()
    if not drx_path then
        log(string.format("No se encontró '%s'.", DRX_NAME), "ERROR")
        log("Crea un PowerGrade con 2 nodos vacíos, expórtalo como DRX y", "ERROR")
        log("colócalo en: " .. (LUT_ROOTS[1] or "carpeta LUT de Resolve"), "ERROR")
        return
    end
    log(string.format("Plantilla DRX: %s", drx_path))

    -- UI para seleccionar carpeta de AMFs
    local fusion_app = fu or fusion or app
    if not (fusion_app and fusion_app.RequestDir) then
        if CONFIG.amf_folder == "" then
            log("Sin UI. Define CONFIG.amf_folder en el script.", "ERROR")
            return
        end
    end

    local prefs      = prefs_load()
    local amf_folder = CONFIG.amf_folder

    if amf_folder == "" then
        amf_folder = trim(fusion_app:RequestDir(prefs["amf_folder"] or "") or "")
        if amf_folder == "" then log("Cancelado.") return end
        prefs["amf_folder"] = amf_folder
        prefs_save(prefs)
    end
    log(string.format("Carpeta AMFs: %s", amf_folder))

    -- Indexar AMFs
    log("Escaneando AMFs...")
    local amf_index = scan_amf_folder(amf_folder)
    if next(amf_index) == nil then
        log("No se encontraron archivos .amf. Verifica la carpeta.", "WARN")
        return
    end

    -- Procesar
    log("--- Procesando timeline ---")
    local stats = process_timeline(cur_timeline, amf_index, drx_path)

    -- Resumen
    log("=== RESUMEN ===")
    log(string.format("  ✓ Clips procesados:           %d", stats.applied   or 0))
    log(string.format("  ↷ Saltados (ya tenían grade): %d", stats.skipped   or 0))
    log(string.format("  ? Sin AMF disponible:         %d", (stats.not_found or 0)))
    log(string.format("  ✗ Errores:                    %d", stats.error     or 0))
    log("=== AutoLoadAMF Completado ===")
end

main()
