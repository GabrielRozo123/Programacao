"""STEP único com Fluido_Estat e Fluido_Rot e faces nomeadas (+ STL de reserva com um 'solid' por nome)."""
import os, math
import cadquery as cq
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDataStd import TDataStd_Name
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs
from OCP.Interface import Interface_Static
from OCP.TopoDS import TopoDS_Compound
from OCP.BRep import BRep_Builder

D = os.path.dirname(os.path.abspath(__file__))
imp = lambda n: cq.importers.importStep(os.path.join(D, n + ".step")).val()
T = {n: imp(n) for n in ("Chicanas", "Agitador", "Asp_Fundo", "Asp_Lateral")}
est, rot = imp("Fluido_Estat"), imp("Fluido_Rot")

from OCP.BRep import BRep_Tool
from OCP.GeomAPI import GeomAPI_ProjectPointOnSurf
from OCP.gp import gp_Pnt
def ponto(face):
    vs, tris = face.tessellate(0.5, 0.2)
    i, j, k = tris[len(tris) // 2]
    c = (vs[i] + vs[j] + vs[k]) * (1 / 3)
    pr = GeomAPI_ProjectPointOnSurf(gp_Pnt(c.x, c.y, c.z), BRep_Tool.Surface_s(face.wrapped))
    q = pr.NearestPoint()
    return cq.Vector(q.X(), q.Y(), q.Z())

def perto(p, s):
    return cq.Vertex.makeVertex(p.x, p.y, p.z).distance(s) < 1e-2

def nome(face, regiao):
    p = ponto(face); r = math.hypot(p.x, p.y); z = p.z
    if abs(r - 600) < 0.05 or ((abs(z - 700) < 0.05 or abs(z - 2960) < 0.05) and r < 600.05):
        return "rotor_if"
    if abs(z - 4124) < 0.05: return "superficie"
    if perto(p, T["Asp_Fundo"]): return "inlet_sub" if abs(z - 362.5) < 0.05 else "asp_fundo"
    if perto(p, T["Asp_Lateral"]): return "inlet_side" if abs(z - 2147.5) < 0.05 else "asp_lateral"
    if perto(p, T["Agitador"]): return "agitador" if regiao == "rot" else "eixo"
    if perto(p, T["Chicanas"]): return "chicanas"
    if z < 300.05 and r < 1000.05: return "fundo"
    if face.geomType() == "CYLINDER" and abs(r - 1000) < 0.05: return "parede"
    return "OUTRO"

grupos = {}
for reg, s in (("estat", est), ("rot", rot)):
    for f in s.Faces():
        grupos.setdefault((reg, nome(f, reg)), []).append(f)
for (reg, n), fs in sorted(grupos.items()):
    print(f"{reg:5s} {n:12s} faces={len(fs):3d} area={sum(f.Area() for f in fs)/1e6:.5f} m2")

# --- STEP com XCAF: 2 corpos nomeados + subshapes (faces) nomeadas ---
doc = TDocStd_Document(TCollection_ExtendedString("XmlOcaf"))
st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
for reg, s, nm in (("estat", est, "Fluido_Estat"), ("rot", rot, "Fluido_Rot")):
    lab = st.AddShape(s.wrapped, False)
    TDataStd_Name.Set_s(lab, TCollection_ExtendedString(nm))
    for (r2, n), fs in grupos.items():
        if r2 != reg: continue
        for f in fs:
            sl = st.AddSubShape(lab, f.wrapped)
            TDataStd_Name.Set_s(sl, TCollection_ExtendedString(n))
Interface_Static.SetIVal_s("write.stepcaf.subshapes.name", 1)
Interface_Static.SetCVal_s("write.step.unit", "MM")
w = STEPCAFControl_Writer(); w.SetNameMode(True)
w.Transfer(doc, STEPControl_AsIs)
w.Write(os.path.join(D, "Biorreator15kL_nomeado.step"))

# --- pós-processo: nomear ADVANCED_FACE pela ordem das faces em cada CLOSED_SHELL ---
import re
arq = os.path.join(D, "Biorreator15kL_nomeado.step")
txt = open(arq).read()
ent = dict(re.findall(r"#(\d+)\s*=\s*([A-Z_]+)\(", txt))
shells = [re.findall(r"#(\d+)", m.group(1)) for m in re.finditer(r"CLOSED_SHELL\('[^']*',\(([^)]*)\)\)", txt)]
mapa = {}
# ordem no arquivo: shells do corpo estático (externo + 2 vazios dos aspersores), depois o rotativo
nest = len(est.Faces())
todas = [fid for x in shells for fid in x]
assert len(todas) == nest + len(rot.Faces()), "contagem de faces"
for s_, ids in ((est, todas[:nest]), (rot, todas[nest:])):
    fs = s_.Faces(); reg = "estat" if s_ is est else "rot"
    for fid, f in zip(ids, fs):
        mapa[fid] = (nome(f, reg), f.geomType())
# conferência: tipo de superfície no STEP x tipo da face
def tipo_superficie(fid):
    m = re.search(r"#%s\s*=\s*ADVANCED_FACE\('[^']*',\([^)]*\),#(\d+)" % fid, txt)
    return ent[m.group(1)]
erros = 0
for fid, (n, gt) in mapa.items():
    ts = tipo_superficie(fid)
    esp = {"PLANE": "PLANE", "CYLINDER": "CYLINDRICAL_SURFACE"}.get(gt)
    if esp and ts != esp: erros += 1
print("faces mapeadas:", len(mapa), " inconsistencias de tipo:", erros)
for fid, (n, gt) in mapa.items():
    txt = re.sub(r"(#%s\s*=\s*ADVANCED_FACE\()''" % fid, r"\1'%s'" % n, txt)
open(arq, "w").write(txt)

# --- STL ASCII de reserva: um 'solid' por região_nome ---
with open(os.path.join(D, "Biorreator15kL_nomeado.stl"), "w") as fo:
    for (reg, n), fs in sorted(grupos.items()):
        fo.write(f"solid {('Est_' if reg=='estat' else 'Rot_') + n}\n")
        for f in fs:
            vs, tris = f.tessellate(0.5, 0.1)
            for a, b, c in tris:
                A, B, C = vs[a], vs[b], vs[c]
                nv = (B - A).cross(C - A)
                L = nv.Length or 1.0
                fo.write(f" facet normal {nv.x/L:e} {nv.y/L:e} {nv.z/L:e}\n  outer loop\n")
                for V in (A, B, C): fo.write(f"   vertex {V.x:.5f} {V.y:.5f} {V.z:.5f}\n")
                fo.write("  endloop\n endfacet\n")
        fo.write(f"endsolid {('Est_' if reg=='estat' else 'Rot_') + n}\n")
