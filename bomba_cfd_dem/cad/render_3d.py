"""Vistas 3D da bomba a partir do STL nomeado, renderizadas com three.js no Chromium headless.

Uso: python render_3d.py   (gera bomba_3d.png, bomba_rotor.png e bomba_voluta.png)
Precisa de node + playwright + chromium (já instalados no container) e de acesso à cdnjs
na primeira execução (three.js r128 é baixado para ~/.cache).
"""
import os, json, base64, urllib.request
import numpy as np
import subprocess, tempfile

D = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.expanduser("~/.cache/three_r128.min.js")
if not os.path.exists(CACHE):
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    urllib.request.urlretrieve("https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js", CACHE)
THREE = open(CACHE).read()

def le_stl(arq):
    grupos, nome, buf = {}, None, []
    with open(arq) as fo:
        for ln in fo:
            ln = ln.strip()
            if ln.startswith("solid "): nome = ln[6:]; grupos[nome] = []
            elif ln.startswith("vertex"): grupos[nome].append([float(v) for v in ln.split()[1:]])
    return {k: np.array(v, dtype=np.float32) for k, v in grupos.items()}

G = le_stl(os.path.join(D, "Bomba_nomeada.stl"))

CORES = {
    "Rotor_pas": "#d6452f", "Rotor_cubo": "#f0a030", "Rotor_disco": "#e8c060",
    "Succao_porca": "#8c564b", "Succao_tubo_succao": "#4f7fbf", "Succao_entrada": "#2b5797",
    "Voluta_voluta": "#5aa469", "Voluta_bocal": "#7fbf7f", "Voluta_tubo_saida": "#4f9f8f",
    "Voluta_saida": "#2b7a6a", "Voluta_lingueta": "#111111", "Voluta_carcaca": "#9aa5b1",
    "Voluta_disco_ext": "#e8c060", "Voluta_cubo_ext": "#f0a030", "Voluta_aro": "#d4a017",
    "Voluta_eixo": "#555555", "Voluta_anel": "#6a3d9a",
    "Rotor_if_voluta": "#9467bd", "Voluta_if_voluta": "#9467bd",
    "Rotor_if_succao": "#17becf", "Succao_if_succao": "#17becf",
}

def cena(itens, cam, alvo, arq, titulo, larg=1400, alt=1000, recorte=None):
    """itens: lista de (grupo, opacidade). recorte: plano (nx,ny,nz,d) para cortar a vista."""
    dados = []
    for k, op in itens:
        if k not in G: continue
        dados.append(dict(nome=k, cor=CORES.get(k, "#888888"), op=op,
                          v=base64.b64encode(G[k].tobytes()).decode()))
    html = f"""<html><body style="margin:0;background:#fff">
<div style="position:absolute;top:12px;left:16px;font:20px sans-serif;color:#222">{titulo}</div>
<script>{THREE}</script><script>
const dados = {json.dumps(dados)};
const R = new THREE.WebGLRenderer({{antialias:true, preserveDrawingBuffer:true}});
R.setSize({larg},{alt}); R.setClearColor(0xffffff); R.localClippingEnabled = true;
document.body.appendChild(R.domElement);
const S = new THREE.Scene();
const C = new THREE.PerspectiveCamera(30, {larg}/{alt}, 1, 5000);
C.up.set(0,0,1); C.position.set(...{list(cam)}); C.lookAt(...{list(alvo)});
S.add(new THREE.AmbientLight(0xffffff, 0.45));
const L1 = new THREE.DirectionalLight(0xffffff, 0.65); L1.position.set(...{list(cam)}); S.add(L1);
const L2 = new THREE.DirectionalLight(0xffffff, 0.3); L2.position.set(-300,-200,500); S.add(L2);
const planos = {json.dumps([recorte] if recorte else [])}.map(p => new THREE.Plane(new THREE.Vector3(p[0],p[1],p[2]), p[3]));
for (const d of dados) {{
  const b = Uint8Array.from(atob(d.v), c => c.charCodeAt(0));
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(b.buffer), 3));
  g.computeVertexNormals();
  const m = new THREE.MeshPhongMaterial({{color:d.cor, side:THREE.DoubleSide, transparent:d.op<1,
     opacity:d.op, depthWrite:d.op>=1, shininess:30, clippingPlanes:planos}});
  S.add(new THREE.Mesh(g, m));
}}
R.render(S, C); document.title = 'ok';
</script></body></html>"""
    tmp = os.path.join(tempfile.mkdtemp(), "cena.html")
    open(tmp, "w").write(html)
    js = f"""const {{chromium}} = require('playwright');
(async () => {{
  const b = await chromium.launch({{args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader']}});
  const pg = await b.newPage({{viewport: {{width: {larg}, height: {alt}}}}});
  await pg.goto('file://{tmp}');
  await pg.waitForFunction("document.title == 'ok'", null, {{timeout: 120000}});
  await pg.screenshot({{path: '{os.path.join(D, arq)}'}}); await b.close();
}})();"""
    subprocess.run(["node", "-e", js], check=True)
    print("gerado", arq)

if __name__ == "__main__":
    # (1) bomba inteira: rotor sólido, carcaça translúcida
    cena([("Rotor_pas", 1), ("Rotor_cubo", 1), ("Succao_porca", 1), ("Voluta_lingueta", 1),
          ("Voluta_disco_ext", 1), ("Voluta_cubo_ext", 1), ("Voluta_aro", 1), ("Voluta_eixo", 1),
          ("Voluta_voluta", 0.28), ("Voluta_bocal", 0.28), ("Voluta_tubo_saida", 0.25), ("Voluta_saida", 0.5),
          ("Voluta_carcaca", 0.25), ("Voluta_anel", 0.6), ("Succao_tubo_succao", 0.18), ("Succao_entrada", 0.4)],
         (620, -560, 520), (40, 60, 60), "bomba_3d.png",
         "Domínio de fluido: sucção (azul), rotor (pás em vermelho), voluta e câmaras laterais (translúcidas)")
    # (2) rotor visto pelo olho, sem o disco frontal: pás 3D, bordo de ataque inclinado
    cena([("Rotor_pas", 1), ("Rotor_cubo", 1), ("Succao_porca", 1)],
         (150, -230, 260), (0, 0, 12), "bomba_rotor.png",
         "Rotor: 6 pás 3D (tipo Francis) sobre o cubo, disco frontal oculto")
    # (3) voluta cortada no plano médio, vista de cima: espiral, lingueta e bocal
    cena([("Voluta_voluta", 1), ("Voluta_bocal", 1), ("Voluta_tubo_saida", 1), ("Voluta_lingueta", 1),
          ("Voluta_carcaca", 1), ("Voluta_aro", 1), ("Voluta_cubo_ext", 1), ("Voluta_eixo", 1),
          ("Rotor_pas", 1), ("Rotor_cubo", 1)],
         (60, -260, 620), (40, 60, 0), "bomba_voluta.png",
         "Voluta cortada em z = 10,5 mm: espiral, lingueta (preto) e bocal difusor", recorte=(0, 0, -1, 10.5))
