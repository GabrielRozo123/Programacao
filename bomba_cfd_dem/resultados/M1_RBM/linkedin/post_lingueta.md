Bom dia, pessoal. Vocês sabiam que uma bomba centrífuga "bate" 145 vezes por segundo? Eu nunca tinha reparado nisso até simular uma.

Montei no Simcenter STAR-CCM+ uma bomba de 6 pás girando a 1450 rpm e coloquei uma sonda de pressão bem na lingueta, aquela quina da carcaça onde a voluta se fecha. A cada pá que passa por ali, a pressão dá um pulso de cerca de 6 kPa. São 6 pulsos por volta e 24 voltas por segundo: 145 pancadas por segundo, o tempo todo, enquanto a bomba opera.

Não é novidade na literatura de bombas (é a chamada frequência de passagem de pá), mas ver acontecendo na tela é outra coisa. E esse pulso tem consequência prática: vibração, ruído e fadiga em mancais, selos, na própria lingueta e na tubulação.

O que mais me chamou atenção, porém, foi o lado da gestão. A simulação simplificada, com o rotor "congelado", roda em minutos e é ótima para triagem. Só que, neste caso, ela superestimou a altura da bomba em 6% e simplesmente não mostra o pulso. A transiente, com o rotor girando de verdade, levou 2,5 horas numa workstation e entregou os valores médios corretos e o pulso.

Para quem coordena projeto, a pergunta não é qual simulação é a melhor, e sim qual risco eu preciso enxergar. Se o problema é rendimento médio, a simplificada resolve. Se é vibração, ruído ou vida útil do equipamento, ela pode esconder justamente o que importa.

Na sua planta, alguém já investigou vibração em bomba olhando para a lingueta? Ou já viu uma decisão de projeto mudar por causa do nível da simulação?

#EngenhariaQuimica #CFD #Bombas #SimcenterSTARCCM #EngenhariaDeProcessos #Confiabilidade #Simulacao
