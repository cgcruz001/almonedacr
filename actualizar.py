"""Lee el Boletín Judicial del día, extrae los remates y actualiza index.html.
Uso: python actualizar.py            (boletín del día)
     python actualizar.py URL        (una edición específica)
"""
import json, re, sys, sqlite3, unicodedata, datetime as dt
from pathlib import Path

PORTAL = "https://boletinjudicial.poder-judicial.go.cr/"
AQUI = Path(__file__).parent

W = dict(cero=0,un=1,uno=1,una=1,dos=2,tres=3,cuatro=4,cinco=5,seis=6,siete=7,ocho=8,nueve=9,diez=10,once=11,
 doce=12,trece=13,catorce=14,quince=15,dieciseis=16,diecisiete=17,dieciocho=18,diecinueve=19,veinte=20,veintiun=21,
 veintiuno=21,veintiuna=21,veintidos=22,veintitres=23,veinticuatro=24,veinticinco=25,veintiseis=26,veintisiete=27,
 veintiocho=28,veintinueve=29,treinta=30,cuarenta=40,cincuenta=50,sesenta=60,setenta=70,ochenta=80,noventa=90,
 cien=100,ciento=100,doscientos=200,trescientos=300,cuatrocientos=400,quinientos=500,seiscientos=600,
 setecientos=700,ochocientos=800,novecientos=900, primero=1)
MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()

def nz(s): return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if not unicodedata.combining(c))

def num(s):
    total = cur = 0; ok = False
    for w in re.findall(r"[a-z0-9]+", nz(s or "")):
        if w.isdigit(): cur += int(w); ok = True
        elif w in W: cur += W[w]; ok = True
        elif w == "mil": cur = cur // 1000 * 1000 + (cur % 1000 or 1) * 1000; ok = True
        elif w in ("millon", "millones"): total += (cur or 1) * 10**6; cur = 0; ok = True
    return total + cur if ok else None

def busca(patron, texto):
    m = re.search(patron, texto, re.I)
    return m.group(1).strip(" .,:") if m else ""

BASE = r"base de(?: la suma de)? (.+?) (COLONES|D[OÓ]LARES)(?: CON (.+?) (?:C[EÉ]NTIMOS|CENTAVOS))?"
DIA = (r"(?:treinta y uno|treinta|veinti\w+|veinte|dieci\w+|primero|uno|dos|tres|cuatro|cinco|seis|siete|ocho|"
       r"nueve|diez|once|doce|trece|catorce|quince|\d{1,2})")
FECHA = (rf"\b(?:del|de|el)\s+(?:d[ií]a\s+)?({DIA})\s+de\s+({'|'.join(MESES)}|setiembre)\s+"
         r"(?:del?\s+)?(?:año\s+)?(dos mil(?: veinti\w+| treinta(?: y \w+)?)?|20\d\d)\b")

def analiza(bloque):
    f = " ".join(bloque.split())
    a = re.split(r"Publ[ií]quese", f, flags=re.I)[0]
    bases = re.findall(BASE, a, re.I)
    if not bases or "remat" not in nz(a): return None
    montos = [num(b[0]) + (num(b[2]) or 0) / 100 for b in bases if num(b[0])]
    if not montos: return None
    fechas = []
    for d, m, y in re.findall(FECHA, a, re.I):
        try:
            x = dt.date(num(y), 9 if nz(m) == "setiembre" else MESES.index(nz(m)) + 1, num(d)).isoformat()
        except (ValueError, TypeError):
            continue
        if x >= "2020" and x not in fechas: fechas.append(x)
    fechas = fechas[:3]
    o = dict(ref=busca(r"^\D{0,5}(\d{10})", f), base=montos[0], cur="CRC" if "COL" in bases[0][1].upper() else "USD",
             dates=fechas, exp=busca(r"(\d\d-\d{6}-\d{4}-[A-Z]{2})", f),
             court=busca(r"[A-Z]{2}\.?,?\s*((?:JUZGADO|TRIBUNAL)[^.]{5,130})", f),
             grav=busca(r"((?:libre de|soportando)[^;]{0,300}?)(?=;| s[aá]quese)", a))
    aviso = []
    if len(fechas) < 3: aviso.append("No se leyeron las tres fechas.")
    if fechas != sorted(fechas): aviso.append("Fechas no consecutivas.")
    if len(montos) < 2 or abs(montos[1] - montos[0] * .75) >= 2: aviso.append("Segunda base no comprobada.")
    if re.search(r"veh[ií]culo|motocicleta", a[:700], re.I):
        marca = busca(r"MARCA:?\s*((?:[A-Z]\.){2,}|[^,;.]+?)(?=,|;|\.| Estilo| Categor)", a).replace(".", "")
        estilo = busca(r"ESTILO:?\s*([^,;.]+?)(?=,|;|\.| Categor)", a)
        anio = busca(r"(?:AÑO|MODELO)(?: FABRICACI[OÓ]N)?:?\s*(\d{4})", a)
        o.update(cat="vehiculo", type="Vehículo", title=" ".join(filter(None, [marca, estilo, anio])) or "Vehículo",
                 plate=busca(r"veh[ií]culo\s*(?:PLACAS?)?(?: N[UÚ]MERO| N[°º])?\s*:?\s*([A-Z]{0,3}[ -]?\d{3,6})\b", a))
    else:
        mat = busca(r"matr[ií]cula(?: de folio real)?(?: n[uú]mero| N[°º])?\s*:?\s*([^,;]+?)(?=,|;| derecho| la cual)", a)
        nat = busca(r"(?:la cual|que) es (?:terreno )?(?:NATURALEZA:? )?([^.]{3,90})", a)
        canton = busca(r"cant[oó]n:?\s*(?:\d+\s*-?\s*)?([A-ZÁÉÍÓÚÑ .]+?)(?=,| de la|;|\.)", a).title()
        prov = busca(r"provincia de (San Jos[eé]|Alajuela|Cartago|Heredia|Guanacaste|Puntarenas|Lim[oó]n)", a).title()
        prov = prov or busca(r"partido de (San Jos[eé]|Alajuela|Cartago|Heredia|Guanacaste|Puntarenas|Lim[oó]n)", a).title()
        prov = {"San Jose": "San José", "Limon": "Limón"}.get(prov, prov)
        u = nat.upper()
        tipo = "Casa" if "CASA" in u else "Lote" if re.search("CONSTRUIR|LOTE|SOLAR", u) else "Finca"
        o.update(cat="inmueble", type=tipo, finca=str(num(mat) or ""), nat=nat, prov=prov, canton=canton,
                 m2=num(busca(r"MIDE:? ([^.;]+?) ?(?:METROS|M2)", a)) or 0,
                 title=f"{tipo} en {canton or prov or 'ubicación por confirmar'}")
    o["warn"] = aviso
    return o

PROVINCIAS = {"San José", "Alajuela", "Cartago", "Heredia"}

def sirve(o):
    return o.get("cat") == "inmueble" and o.get("prov") in PROVINCIAS

def de_linea(linea):
    """Convierte una línea producida por extraer.js."""
    ref, exp, finca, base, cur, fechas, prov, canton, m2, nat, grav, court, ok2 = linea.split("|")
    u = nat.upper()
    tipo = "Casa" if "CASA" in u else "Lote" if re.search("CONSTRUIR|LOTE|SOLAR", u) else "Finca"
    fechas = [f for f in fechas.split(",") if f]
    aviso = []
    if len(fechas) < 3: aviso.append("No se leyeron las tres fechas.")
    if fechas != sorted(fechas): aviso.append("Fechas no consecutivas.")
    if ok2.strip() != "1": aviso.append("Segunda base no comprobada.")
    return dict(ref=ref, exp=exp, finca=finca, base=float(base), cur=cur, dates=fechas, prov=prov, canton=canton,
                m2=int(float(m2)), nat=nat, grav=grav or "Ver gravámenes en el edicto", court=court, cat="inmueble", type=tipo,
                title=f"{tipo} en {canton or prov}", warn=aviso)

def descarga(url=None):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        nav = p.chromium.launch(); pag = nav.new_page()
        if not url:
            pag.goto(PORTAL, wait_until="networkidle", timeout=90000)
            url = pag.locator("a[href*='nexuspj'][href*='/document/']").first.get_attribute("href")
        pag.goto(url, wait_until="networkidle", timeout=120000)
        try:
            pag.wait_for_function("document.body.innerText.includes('Referencia N')", timeout=90000)
        except Exception:
            print("DIAGNOSTICO título:", pag.title())
            print("DIAGNOSTICO texto:", " ".join(pag.inner_text("body").split())[:600])
            nav.close()
            sys.exit("El portal no entregó el texto del boletín. No se modificó nada.")
        texto = pag.inner_text("body"); nav.close()
    return url, texto

def main():
    if len(sys.argv) > 1 and sys.argv[1].endswith(".psv"):   # salida de extraer.js: actualizar.py nuevos.psv URL
        texto = Path(sys.argv[1]).read_text("utf-8")
        if texto.lstrip().startswith("["):   # resultado de get_page_text guardado como JSON
            texto = json.loads(texto)[0]["text"]
        if "@@INI@@" not in texto or "@@FIN@@" not in texto: sys.exit("Texto incompleto. No se modificó nada.")
        texto = texto.split("@@INI@@")[1].split("@@FIN@@")[0]
        lineas = re.split(r"\s+(?=\d{10}\|)", texto.strip())
        return guardar([de_linea(l.strip()) for l in lineas if l.strip()], sys.argv[2] if len(sys.argv) > 2 else PORTAL)
    if len(sys.argv) > 1 and Path(sys.argv[1]).is_file():   # texto guardado: actualizar.py boletin.txt URL
        texto = Path(sys.argv[1]).read_text("utf-8")
        url = sys.argv[2] if len(sys.argv) > 2 else PORTAL
    else:
        url, texto = descarga(sys.argv[1] if len(sys.argv) > 1 else None)
    # La "Referencia N°" va al FINAL de cada edicto.
    trozos = re.split(r"Referencia N°:?\s*(\d{10})", texto)
    edictos = [f"{ref} " + re.sub(r"^\s*, publicaci[oó]n[^\n]*?de \d+", "", cuerpo)
               for cuerpo, ref in zip(trozos[::2], trozos[1::2])]
    nuevos = [o for o in map(analiza, edictos) if o and o["ref"]]
    guardar(nuevos, url)

def guardar(nuevos, url):
    if not nuevos: sys.exit("No se extrajo ningún remate. No se modificó nada.")
    leidos = len(nuevos)
    nuevos = [o for o in nuevos if sirve(o)]
    db = sqlite3.connect(AQUI / "remates.db")
    db.execute("CREATE TABLE IF NOT EXISTS remates(clave TEXT PRIMARY KEY, datos TEXT)")
    def guarda(o):
        clave = "|".join([o["exp"] or o["ref"], o.get("finca") or o.get("plate") or str(o["base"])])
        db.execute("INSERT OR REPLACE INTO remates VALUES(?,?)", (clave, json.dumps(o, ensure_ascii=False)))
    # La primera vez conserva los remates que la página ya trae.
    if not db.execute("SELECT 1 FROM remates LIMIT 1").fetchone():
        previo = re.search(r"^const DATA=(.*);$", (AQUI / "index.html").read_text("utf-8"), re.M)
        for o in json.loads(previo.group(1)) if previo else []: guarda(o)
    for o in nuevos:
        o["src"] = url
        guarda(o)
    db.commit()
    hoy = dt.date.today().isoformat()
    todos = [json.loads(d) for (d,) in db.execute("SELECT datos FROM remates")]
    vigentes = [o for o in todos if sirve(o) and (not o["dates"] or max(o["dates"]) >= hoy)]
    for i, o in enumerate(vigentes): o["id"] = i
    html = AQUI / "index.html"
    datos = json.dumps(vigentes, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    s, n = re.subn(r"^const DATA=.*;$", lambda m: f"const DATA={datos};", html.read_text("utf-8"), count=1, flags=re.M)
    if not n: sys.exit("No se encontró const DATA en index.html")
    s = s.replace('href="${SRC}"', 'href="${o.src||SRC}"').replace("Boletín Judicial N.° 239</a>", "Boletín Judicial</a>")
    s = re.sub(r'<div class="demo">.*?</div></div>',
               f'<div class="demo"><div class="w">Edictos del Boletín Judicial. Actualizado: {hoy}. '
               'Extracción automática: confirme cada dato en la fuente.</div></div>', s, flags=re.S)
    html.write_text(s, "utf-8")
    print(f"{leidos} remates leídos, {len(nuevos)} propiedades en las cuatro provincias, {len(vigentes)} vigentes en la página.")

if __name__ == "__main__":
    main()
