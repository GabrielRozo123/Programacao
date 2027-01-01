#!/usr/bin/env python3
"""O medidor precisa acusar as frases que o Gabriel cortou e aceitar as que ele escreveu no lugar."""
import re, unittest
import medir_escrita as m

PARES = [  # (marca, frase cortada, frase do Gabriel)
 ("anúncio vazio", "O valor de D merece escrutínio à parte, por ser o parâmetro mais incerto.", "Por ser o parâmetro mais incerto do modelo, D foi submetido a uma análise de sensibilidade."),
 ("anúncio vazio", "Registre-se, por fim, que a configuração de reator responde a essas dificuldades.", "Além disso, a configuração do reator responde a essas dificuldades de formas distintas."),
 ("anúncio vazio", "Convém contrastar esse valor com o que se obtinha na etapa anterior.", "Esse resultado difere significativamente da estimativa preliminar obtida na etapa anterior do trabalho."),
 ("não X, e sim Y", "O valor baixo não constitui deficiência do catalisador, e sim consequência direta da relação.", "A baixa conversão por passe decorre diretamente da razão entre o comprimento do canal e o de entrada."),
 ("não X, e sim Y", "A incerteza dominante não é numérica, e sim de parâmetro.", "A incerteza paramétrica supera o erro numérico."),
 ("metáfora ou coloquial", "Empilhadas com os canais alinhados, o escoamento enxerga um canal contínuo.", "Empilhadas com os canais alinhados, o fluido escoa como em um canal contínuo."),
 ("metáfora ou coloquial", "O monitor permaneceu cravado no valor da alimentação.", "O monitor permaneceu constante no valor da alimentação."),
 ("metáfora ou coloquial", "O excesso não é, entretanto, gratuito.", "O emprego de excesso de álcool, entretanto, eleva o custo energético a jusante."),
 ("metáfora ou coloquial", "A simulação completa é inviável e, felizmente, desnecessária.", "A simulação tridimensional demanda alto custo computacional e pode ser evitada."),
 ("travessão", "O máximo fica a 66 µm da parede — longe da superfície.", "O máximo fica a 66 µm da parede."),
]

class T(unittest.TestCase):
    def test_pares_do_autor(s):
        for k, antes, depois in PARES:
            rx = m.MARCAS[k][0]
            s.assertTrue(re.search(rx, antes, re.I), f"não acusou: {antes}"); s.assertFalse(re.search(rx, depois, re.I), f"acusou à toa: {depois}")

    def test_latex_vira_prosa(s):
        t = "Texto com \\SI{1.4}{\\percent} e $x^2$ citado por \\textcite{Melo2023} na Equação~\\eqref{eq:a}.\n\\begin{equation}\nmerece\n\\end{equation}\n% convém registrar\n"
        p = m.prosa_tex(t); s.assertEqual(len(p), 1); s.assertNotIn("merece", p[0][1]); s.assertNotIn("convém", p[0][1]); s.assertIn("Melo", p[0][1])

if __name__ == "__main__": unittest.main()
