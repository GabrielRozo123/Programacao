"""Execução do STAR-CCM+ em batch.

Segue o manual (Running the Macro in Batch Mode):
    starccm+ -batch macro.java caso.sim -jvmargs -Dnome=valor
e a macro lê os parâmetros com System.getProperty("nome").
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Optional

MACROS = Path(__file__).parent / "macros"
MACRO_EXTRACAO = MACROS / "ExtrairResumo.java"


def executavel_padrao() -> str:
    """Caminho do starccm+: variável CAEKIT_STARCCM, senão o do PATH.

    No Windows o lançador é starccm+.bat: o subprocess não o acha pelo nome
    sozinho, então resolvemos com shutil.which (que respeita o PATHEXT)."""
    nome = os.environ.get("CAEKIT_STARCCM", "starccm+")
    return shutil.which(nome) or nome


def _escapar_propriedade(texto: str) -> str:
    """Escapa um valor para o formato .properties do Java (barra invertida, não-ASCII)."""
    saida = []
    for ch in texto:
        if ch == "\\":
            saida.append("\\\\")
        elif ord(ch) > 126:
            saida.append(f"\\u{ord(ch):04x}")
        else:
            saida.append(ch)
    return "".join(saida)


def preparar_macro(macro: str | Path, pasta: Path, propriedades: dict[str, str]) -> Path:
    """Copia a macro para pasta/_macro com um caekit.properties ao lado.

    A macro lê o caekit.properties da pasta dela (resolvePath). Assim os parâmetros
    não passam pela linha de comando: nada de -jvmargs repetido nem aspas quebrando
    caminhos com espaço ou acento ("Área de Trabalho") no Windows."""
    destino = pasta / "_macro"
    destino.mkdir(parents=True, exist_ok=True)
    copia = destino / Path(macro).name
    shutil.copyfile(macro, copia)
    linhas = ["# gerado pelo caekit rodar"]
    linhas += [f"{chave}={_escapar_propriedade(str(valor))}" for chave, valor in propriedades.items()]
    (destino / "caekit.properties").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    return copia


def montar_comando(
    sim: Optional[str | Path],
    macro: str | Path = MACRO_EXTRACAO,
    propriedades: Optional[dict[str, str]] = None,
    starccm: Optional[str] = None,
    np: Optional[int] = None,
    extras: Optional[list[str]] = None,
) -> list[str]:
    """Monta a linha de comando. sim=None cria uma simulação nova (-new)."""
    cmd = [starccm or executavel_padrao()]
    if np:
        cmd += ["-np", str(np)]
    cmd += list(extras or [])
    if sim is None:
        cmd.append("-new")
    cmd += ["-batch", str(Path(macro).resolve())]
    for chave, valor in (propriedades or {}).items():
        cmd += ["-jvmargs", f"-D{chave}={valor}"]
    if sim is not None:
        cmd.append(str(Path(sim).resolve()))
    return cmd


def rodar(cmd: list[str], log: Path) -> int:
    """Roda o comando gravando stdout/stderr no log; devolve o código de saída."""
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "w", encoding="utf-8", errors="replace") as f:
        processo = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT)
    return processo.returncode
