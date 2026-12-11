"""Linha de comando do CAEKit.

    python -m caekit checkup   <pasta_ou_resumo.json> [--criterios c.json]
    python -m caekit relatorio <pasta_ou_resumo.json> -o rel.pptx [--modelo padrao.pptx]
    python -m caekit rodar     <caso.sim> [-o pasta] [--np 8] [--relatorio rel.pptx] [--dry-run]
"""

from __future__ import annotations

import argparse
import os
import shlex
import subprocess
import sys
from pathlib import Path

from . import batch, checkup, esquema, relatorio

# Código de saída do check-up: útil para encadear em scripts/fila de jobs.
_CODIGO_SAIDA = {checkup.OK: 0, checkup.ATENCAO: 1, checkup.PROBLEMA: 2}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="caekit", description="Kit CAExperts de automação para STAR-CCM+")
    sub = parser.add_subparsers(dest="comando", required=True)

    p = sub.add_parser("checkup", help="avalia convergência e setup a partir do resumo extraído")
    p.add_argument("resumo", help="pasta de saída da macro ou caminho do resumo.json")
    p.add_argument("--criterios", help="JSON com critérios que sobrescrevem os padrões")
    _args_ignorar(p)
    p.add_argument("--md", help="também grava o check-up neste arquivo Markdown")

    p = sub.add_parser("relatorio", help="gera apresentação .pptx com setup, convergência, resultados e check-up")
    p.add_argument("resumo")
    p.add_argument("-o", "--saida", required=True, help="arquivo .pptx de saída")
    p.add_argument("--modelo", help="pptx da empresa usado como base (layouts/identidade visual)")
    p.add_argument("--titulo")
    p.add_argument("--subtitulo")
    p.add_argument("--criterios")
    _args_ignorar(p)
    _args_layout(p)

    p = sub.add_parser("rodar", help="roda a extração em batch no STAR-CCM+ e faz o check-up")
    p.add_argument("sim", help="arquivo .sim")
    p.add_argument("-o", "--saida", help="pasta de saída (padrão: <caso>_caekit ao lado do .sim)")
    p.add_argument("--macro", default=str(batch.MACRO_EXTRACAO))
    p.add_argument("--starccm", help="executável do STAR-CCM+ (ou variável CAEKIT_STARCCM)")
    p.add_argument("--np", type=int, help="número de processos")
    p.add_argument("--cenas", action="store_true", help="exporta PNG de todas as cenas")
    p.add_argument("-D", dest="props", action="append", default=[], metavar="CHAVE=VALOR",
                   help="propriedade extra passada à macro (repetível)")
    p.add_argument("--extra", default="", help="argumentos extras para o starccm+, entre aspas")
    p.add_argument("--criterios")
    _args_ignorar(p)
    p.add_argument("--relatorio", help="também gera este .pptx ao final")
    p.add_argument("--modelo")
    _args_layout(p)
    p.add_argument("--dry-run", action="store_true", help="só mostra o comando")

    args = parser.parse_args(argv)
    return {"checkup": _checkup, "relatorio": _relatorio, "rodar": _rodar}[args.comando](args)


def _carregar(args):
    """Resumo + critérios, já sem o que o projeto mandou ignorar."""
    resumo = esquema.carregar(args.resumo)
    criterios = checkup.carregar_criterios(args.criterios)
    padroes = list(criterios.get("ignorar") or []) + list(getattr(args, "ignorar", None) or [])
    removidos = esquema.filtrar(resumo, padroes)
    if removidos:
        print(f"Ignorados ({len(removidos)}): {', '.join(removidos)}", file=sys.stderr)
    return resumo, criterios


def _args_ignorar(p) -> None:
    p.add_argument("--ignorar", action="append", metavar="PADRAO",
                   help="ignora gráficos/reports/cenas com este nome (aceita *, repetível): --ignorar 'Nusselt*'")


def _args_layout(p) -> None:
    p.add_argument("--layout-capa", help="nome do layout da capa no modelo (padrão: o do 1º slide)")
    p.add_argument("--layout-conteudo", help="nome do layout dos slides de conteúdo (padrão: o mais usado)")


def _checkup(args) -> int:
    resumo, criterios = _carregar(args)
    achados = checkup.rodar_checkup(resumo, criterios)
    texto = checkup.formatar_texto(resumo, achados)
    print(texto)
    if args.md:
        Path(args.md).write_text(texto, encoding="utf-8")
    return _CODIGO_SAIDA[checkup.veredito(achados)]


def _relatorio(args) -> int:
    resumo, criterios = _carregar(args)
    achados = checkup.rodar_checkup(resumo, criterios)
    saida = relatorio.gerar_pptx(resumo, achados, args.saida, modelo=args.modelo, titulo=args.titulo,
                                 subtitulo=args.subtitulo, criterios=criterios,
                                 layout_capa=args.layout_capa, layout_conteudo=args.layout_conteudo)
    print(f"Relatório gravado em {saida}")
    return 0


def _rodar(args) -> int:
    sim = Path(args.sim)
    saida = Path(args.saida) if args.saida else sim.with_name(sim.stem + "_caekit")
    props = {"caekit.saida": str(saida.resolve())}
    if args.cenas:
        props["caekit.cenas"] = "true"
    for item in args.props:
        chave, _, valor = item.partition("=")
        props[chave] = valor
    if not args.dry_run and not sim.is_file():
        print(f"Arquivo não encontrado: {sim}", file=sys.stderr)
        return 3
    if args.dry_run:  # só mostra; não grava nada
        macro = saida.resolve() / "_macro" / Path(args.macro).name
        print("caekit.properties que seria gravado ao lado da macro:")
        for chave, valor in props.items():
            print(f"  {chave}={valor}")
    else:
        macro = batch.preparar_macro(args.macro, saida, props)
        print(f"Opções gravadas em {macro.parent / 'caekit.properties'}")
    cmd = batch.montar_comando(sim, macro, None, starccm=args.starccm, np=args.np,
                               extras=shlex.split(args.extra, posix=os.name != "nt"))
    print("Comando:", subprocess.list2cmdline(cmd) if os.name == "nt" else " ".join(shlex.quote(c) for c in cmd))
    if args.dry_run:
        return 0

    print("Rodando o STAR-CCM+ em batch (pode levar alguns minutos)...", flush=True)
    print(f"Log do STAR (abra para acompanhar): {saida / 'starccm_batch.log'}", flush=True)
    codigo = batch.rodar(cmd, saida / "starccm_batch.log")
    if codigo != 0 or not (saida / "resumo.json").is_file():
        print(f"O STAR-CCM+ terminou com código {codigo}. Veja o log: {saida / 'starccm_batch.log'}", file=sys.stderr)
        return 3

    args.resumo, args.md = str(saida), str(saida / "checkup.md")
    resultado = _checkup(args)
    if args.relatorio:
        args.saida, args.titulo, args.subtitulo = args.relatorio, None, None
        _relatorio(args)
    return resultado


if __name__ == "__main__":
    sys.exit(main())
