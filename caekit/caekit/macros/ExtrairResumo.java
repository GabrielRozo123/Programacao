// CAEKit - macro de extracao do resumo de uma simulacao (formato caekit-resumo/1)
//
// O que faz: le a simulacao ativa e grava, numa pasta de saida,
//   resumo.json          -> regioes, contornos, continuos/modelos, malha, reports, solvers
//   graficos/*.csv       -> exportacao de cada plot (residuos, monitores, XY)
//   cenas/*.png          -> hardcopy de cada cena (opcional, -Dcaekit.cenas=true)
//
// Uso em batch (uma linha):
//   starccm+ -batch ExtrairResumo.java caso.sim -jvmargs -Dcaekit.saida=C:\projetos\caso\caekit
// Uso na interface: File > Macro > Play Macro... (grava em ./caekit_saida, ao lado da macro)
//   Na interface nao ha -jvmargs: as mesmas opcoes podem ir num arquivo caekit.properties
//   ao lado da macro (ex.: caekit.cenas=true). O que vier por -D prevalece sobre o arquivo.
//
// Propriedades opcionais (-jvmargs -Dnome=valor):
//   caekit.saida         pasta de saida (padrao: caekit_saida ao lado da macro)
//   caekit.cenas         true para gravar PNG das cenas (padrao: false)
//   caekit.cena_largura  largura do PNG em pixels (padrao: 1600)
//   caekit.cena_altura   altura do PNG em pixels (padrao: 900)
//
// Decisao de projeto: a macro so referencia diretamente StarMacro e Simulation.
// Todo o resto da API e chamado por reflexao (pelo nome do metodo). Assim ela
// compila em qualquer versao do STAR-CCM+; o que nao existir na versao instalada
// vira um item em "avisos_extracao" no JSON, em vez de erro de compilacao.

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStreamReader;
import java.io.OutputStreamWriter;
import java.io.Reader;
import java.io.Writer;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.nio.charset.StandardCharsets;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collection;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Properties;
import java.util.Set;

import star.common.Simulation;
import star.common.StarMacro;

public class ExtrairResumo extends StarMacro {

    private static final String FORMATO = "caekit-resumo/1";

    private final List<String> avisos = new ArrayList<>();
    private final Set<String> nomesUsados = new HashSet<>();

    @Override
    public void execute() {
        Simulation sim = getActiveSimulation();
        carregarPropriedades(sim);

        String saida = System.getProperty("caekit.saida");
        if (saida == null || saida.trim().isEmpty()) {
            saida = resolvePath("caekit_saida");
        }
        File pasta = new File(saida);
        pasta.mkdirs();

        Map<String, Object> raiz = new LinkedHashMap<>();
        raiz.put("formato", FORMATO);
        raiz.put("simulacao", extrairSimulacao(sim));
        raiz.put("regioes", extrairRegioes(sim));
        raiz.put("continuos", extrairContinuos(sim));
        raiz.put("malha", extrairMalha(sim));
        raiz.put("relatorios", extrairRelatorios(sim));
        raiz.put("graficos", exportarGraficos(sim, new File(pasta, "graficos")));
        if (Boolean.parseBoolean(System.getProperty("caekit.cenas", "false"))) {
            raiz.put("cenas", exportarCenas(sim, new File(pasta, "cenas")));
        } else {
            raiz.put("cenas", new ArrayList<Object>());
        }
        raiz.put("avisos_extracao", avisos);

        File arquivo = new File(pasta, "resumo.json");
        StringBuilder sb = new StringBuilder();
        escreverJson(sb, raiz, 0);
        sb.append('\n');
        try (Writer w = new OutputStreamWriter(new FileOutputStream(arquivo), StandardCharsets.UTF_8)) {
            w.write(sb.toString());
        } catch (Exception e) {
            throw new RuntimeException("CAEKit: falha ao gravar " + arquivo.getAbsolutePath(), e);
        }
        log(sim, "CAEKit: resumo gravado em " + arquivo.getAbsolutePath()
                + " (" + avisos.size() + " aviso(s) de extracao)");
    }

    /**
     * Le caekit.properties ao lado da macro (se existir). Permite ligar opcoes pela
     * interface, onde nao ha -jvmargs. O que vier por -D na linha de comando prevalece.
     */
    private void carregarPropriedades(Simulation sim) {
        File arquivo = new File(resolvePath("caekit.properties"));
        if (!arquivo.isFile()) {
            return;
        }
        Properties props = new Properties();
        try (Reader r = new InputStreamReader(new FileInputStream(arquivo), StandardCharsets.UTF_8)) {
            props.load(r);
        } catch (Exception e) {
            avisos.add("caekit.properties: " + descrever(e));
            return;
        }
        for (String chave : props.stringPropertyNames()) {
            if (System.getProperty(chave) == null) {
                System.setProperty(chave, props.getProperty(chave).trim());
            }
        }
        log(sim, "CAEKit: opcoes lidas de " + arquivo.getAbsolutePath());
    }

    // ------------------------------------------------------------------ secoes

    private Map<String, Object> extrairSimulacao(Simulation sim) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("nome", nome(sim));
        m.put("arquivo", texto(chamarOpcional(sim, "getSessionPath")));
        m.put("data_extracao", LocalDateTime.now().format(DateTimeFormatter.ISO_LOCAL_DATE_TIME));

        Object iterador = chamar(sim, "getSimulationIterator");
        m.put("iteracao", numero(chamar(iterador, "getCurrentIteration")));

        Object solucao = chamar(sim, "getSolution");
        m.put("tempo_fisico_s", numero(chamar(solucao, "getPhysicalTime")));

        List<Object> solvers = new ArrayList<>();
        for (Object s : lista(chamarPrimeiro(chamar(sim, "getSolverManager"), "getObjects"))) {
            solvers.add(s.getClass().getSimpleName());
        }
        m.put("solvers", solvers);
        return m;
    }

    private List<Object> extrairRegioes(Simulation sim) {
        List<Object> regioes = new ArrayList<>();
        Object gerente = chamar(sim, "getRegionManager");
        for (Object r : lista(chamarPrimeiro(gerente, "getRegions", "getObjects"))) {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("nome", nome(r));
            m.put("tipo", r.getClass().getSimpleName());
            Object continuo = chamarOpcional(r, "getPhysicsContinuum");
            m.put("continuo", continuo == null ? null : nome(continuo));

            List<Object> contornos = new ArrayList<>();
            Object gb = chamar(r, "getBoundaryManager");
            for (Object b : lista(chamarPrimeiro(gb, "getBoundaries", "getObjects"))) {
                Map<String, Object> c = new LinkedHashMap<>();
                c.put("nome", nome(b));
                Object tipo = chamarOpcional(b, "getBoundaryType");
                c.put("tipo", tipo == null ? b.getClass().getSimpleName() : nome(tipo));
                contornos.add(c);
            }
            m.put("contornos", contornos);
            regioes.add(m);
        }
        return regioes;
    }

    private List<Object> extrairContinuos(Simulation sim) {
        List<Object> continuos = new ArrayList<>();
        Object gerente = chamar(sim, "getContinuumManager");
        for (Object c : lista(chamarPrimeiro(gerente, "getObjects"))) {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("nome", nome(c));
            m.put("tipo", c.getClass().getSimpleName());
            List<Object> modelos = new ArrayList<>();
            List<Object> classes = new ArrayList<>();
            Object gm = chamarOpcional(c, "getModelManager");
            for (Object mod : lista(chamarPrimeiro(gm, "getObjects"))) {
                modelos.add(nome(mod));
                classes.add(mod.getClass().getSimpleName());
            }
            m.put("modelos", modelos);
            m.put("modelos_classes", classes);
            continuos.add(m);
        }
        return continuos;
    }

    private Map<String, Object> extrairMalha(Simulation sim) {
        // A VALIDAR na versao instalada: nomes do objeto e do metodo de contagem.
        Map<String, Object> m = new LinkedHashMap<>();
        Object representacoes = chamar(sim, "getRepresentationManager");
        Object volume = chamarOpcional(representacoes, "getObject", "Volume Mesh");
        m.put("representacao", volume == null ? null : nome(volume));
        m.put("n_celulas", volume == null ? null
                : numero(chamarPrimeiro(volume, "getCellCount", "getNumberOfCells")));
        return m;
    }

    private List<Object> extrairRelatorios(Simulation sim) {
        List<Object> relatorios = new ArrayList<>();
        Object gerente = chamar(sim, "getReportManager");
        for (Object r : lista(chamarPrimeiro(gerente, "getObjects"))) {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("nome", nome(r));
            m.put("tipo", r.getClass().getSimpleName());
            m.put("valor", numero(chamarPrimeiro(r, "getReportMonitorValue", "getValue")));
            Object unidade = chamarOpcional(r, "getUnits");
            m.put("unidade", unidade == null ? "" : nome(unidade));
            relatorios.add(m);
        }
        return relatorios;
    }

    private List<Object> exportarGraficos(Simulation sim, File pasta) {
        pasta.mkdirs();
        List<Object> graficos = new ArrayList<>();
        Object gerente = chamar(sim, "getPlotManager");
        for (Object p : lista(chamarPrimeiro(gerente, "getObjects"))) {
            String nome = nome(p);
            File arquivo = new File(pasta, nomeArquivo(nome) + ".csv");
            String caminho = arquivo.getAbsolutePath();
            boolean ok = tentar(p, "export", caminho, ",") || tentar(p, "export", caminho);
            if (ok && arquivo.isFile()) {
                Map<String, Object> m = new LinkedHashMap<>();
                m.put("nome", nome);
                m.put("tipo", p.getClass().getSimpleName());
                m.put("arquivo", "graficos/" + arquivo.getName());
                graficos.add(m);
            } else {
                avisos.add("Grafico '" + nome + "': exportacao para CSV nao funcionou");
            }
        }
        return graficos;
    }

    private List<Object> exportarCenas(Simulation sim, File pasta) {
        pasta.mkdirs();
        int largura = Integer.parseInt(System.getProperty("caekit.cena_largura", "1600"));
        int altura = Integer.parseInt(System.getProperty("caekit.cena_altura", "900"));
        List<Object> cenas = new ArrayList<>();
        Object gerente = chamar(sim, "getSceneManager");
        for (Object s : lista(chamarPrimeiro(gerente, "getScenes", "getObjects"))) {
            String nome = nome(s);
            File arquivo = new File(pasta, nomeArquivo(nome) + ".png");
            String caminho = arquivo.getAbsolutePath();
            // A VALIDAR: a assinatura de printAndWait muda entre versoes.
            boolean ok = tentar(s, "printAndWait", caminho, 1, largura, altura, true, false)
                    || tentar(s, "printAndWait", caminho, 1, largura, altura);
            if (ok && arquivo.isFile()) {
                Map<String, Object> m = new LinkedHashMap<>();
                m.put("nome", nome);
                m.put("arquivo", "cenas/" + arquivo.getName());
                cenas.add(m);
            } else {
                avisos.add("Cena '" + nome + "': hardcopy PNG nao funcionou");
            }
        }
        return cenas;
    }

    // --------------------------------------------------------------- reflexao

    /** Chama um metodo publico pelo nome. Se nao existir ou falhar, registra aviso e devolve null. */
    private Object chamar(Object alvo, String metodo, Object... args) {
        return chamarPrimeiro(alvo, new String[] {metodo}, args, true);
    }

    /** Igual a chamar(), mas sem registrar aviso quando o metodo nao existe. */
    private Object chamarOpcional(Object alvo, String metodo, Object... args) {
        return chamarPrimeiro(alvo, new String[] {metodo}, args, false);
    }

    /** Tenta varios nomes de metodo sem argumentos, na ordem; avisa so se nenhum existir. */
    private Object chamarPrimeiro(Object alvo, String... metodos) {
        return chamarPrimeiro(alvo, metodos, new Object[0], true);
    }

    private Object chamarPrimeiro(Object alvo, String[] metodos, Object[] args, boolean avisar) {
        if (alvo == null) {
            return null;
        }
        for (String metodo : metodos) {
            Method m = acharMetodo(alvo.getClass(), metodo, args);
            if (m == null) {
                continue;
            }
            try {
                return invocar(m, alvo, args);
            } catch (Throwable e) {
                avisos.add(alvo.getClass().getSimpleName() + "." + metodo + "(): " + descrever(e));
                return null;
            }
        }
        if (avisar) {
            avisos.add(alvo.getClass().getSimpleName() + "." + String.join("/", metodos)
                    + "(): metodo nao encontrado nesta versao");
        }
        return null;
    }

    /** Executa o metodo se existir; true se rodou sem excecao. Nao registra aviso. */
    private boolean tentar(Object alvo, String metodo, Object... args) {
        if (alvo == null) {
            return false;
        }
        Method m = acharMetodo(alvo.getClass(), metodo, args);
        if (m == null) {
            return false;
        }
        try {
            invocar(m, alvo, args);
            return true;
        } catch (Throwable e) {
            return false;
        }
    }

    private static Object invocar(Method m, Object alvo, Object[] args) throws Throwable {
        try {
            try {
                return m.invoke(alvo, args);
            } catch (IllegalAccessException e) {
                // metodo publico declarado em classe nao publica
                m.setAccessible(true);
                return m.invoke(alvo, args);
            }
        } catch (InvocationTargetException e) {
            throw e.getCause() != null ? e.getCause() : e;
        }
    }

    private static Method acharMetodo(Class<?> classe, String nome, Object[] args) {
        for (Method m : classe.getMethods()) {
            if (!m.getName().equals(nome) || m.getParameterCount() != args.length) {
                continue;
            }
            Class<?>[] tipos = m.getParameterTypes();
            boolean compativel = true;
            for (int i = 0; i < tipos.length && compativel; i++) {
                compativel = aceita(tipos[i], args[i]);
            }
            if (compativel) {
                return m;
            }
        }
        return null;
    }

    private static final Map<Class<?>, Class<?>> EMBRULHOS = new HashMap<>();
    static {
        EMBRULHOS.put(int.class, Integer.class);
        EMBRULHOS.put(long.class, Long.class);
        EMBRULHOS.put(double.class, Double.class);
        EMBRULHOS.put(float.class, Float.class);
        EMBRULHOS.put(boolean.class, Boolean.class);
        EMBRULHOS.put(short.class, Short.class);
        EMBRULHOS.put(byte.class, Byte.class);
        EMBRULHOS.put(char.class, Character.class);
    }

    private static boolean aceita(Class<?> tipo, Object arg) {
        if (arg == null) {
            return !tipo.isPrimitive();
        }
        if (tipo.isPrimitive()) {
            return EMBRULHOS.get(tipo) == arg.getClass();
        }
        return tipo.isInstance(arg);
    }

    // -------------------------------------------------------------- utilitarios

    private String nome(Object o) {
        if (o == null) {
            return null;
        }
        Method m = acharMetodo(o.getClass(), "getPresentationName", new Object[0]);
        if (m != null) {
            try {
                Object r = invocar(m, o, new Object[0]);
                if (r != null) {
                    return r.toString();
                }
            } catch (Throwable e) {
                // cai no toString abaixo
            }
        }
        return o.toString();
    }

    private static List<Object> lista(Object o) {
        if (o instanceof Collection) {
            return new ArrayList<Object>((Collection<?>) o);
        }
        if (o instanceof Object[]) {
            return new ArrayList<Object>(Arrays.asList((Object[]) o));
        }
        return new ArrayList<Object>();
    }

    private static Object numero(Object o) {
        if (o instanceof Integer || o instanceof Long || o instanceof Short) {
            return ((Number) o).longValue();
        }
        if (o instanceof Number) {
            return ((Number) o).doubleValue();
        }
        return null;
    }

    private static String texto(Object o) {
        return o == null ? null : o.toString();
    }

    private String nomeArquivo(String nome) {
        String base = (nome == null ? "sem_nome" : nome).replaceAll("[^A-Za-z0-9._-]+", "_");
        if (base.isEmpty()) {
            base = "sem_nome";
        }
        String candidato = base;
        int n = 2;
        while (!nomesUsados.add(candidato.toLowerCase())) {
            candidato = base + "_" + n++;
        }
        return candidato;
    }

    private static String descrever(Throwable e) {
        String msg = e.getMessage();
        return e.getClass().getSimpleName() + (msg == null ? "" : ": " + msg);
    }

    private void log(Simulation sim, String mensagem) {
        if (!tentar(sim, "println", mensagem)) {
            System.out.println(mensagem);
        }
    }

    // --------------------------------------------------------------------- JSON

    private static void escreverJson(StringBuilder sb, Object o, int nivel) {
        if (o == null) {
            sb.append("null");
        } else if (o instanceof String) {
            escreverTexto(sb, (String) o);
        } else if (o instanceof Boolean) {
            sb.append(o.toString());
        } else if (o instanceof Long || o instanceof Integer) {
            sb.append(o.toString());
        } else if (o instanceof Number) {
            double d = ((Number) o).doubleValue();
            sb.append(Double.isNaN(d) || Double.isInfinite(d) ? "null" : Double.toString(d));
        } else if (o instanceof Map) {
            Map<?, ?> mapa = (Map<?, ?>) o;
            if (mapa.isEmpty()) {
                sb.append("{}");
                return;
            }
            sb.append("{\n");
            int i = 0;
            for (Map.Entry<?, ?> e : mapa.entrySet()) {
                recuo(sb, nivel + 1);
                escreverTexto(sb, String.valueOf(e.getKey()));
                sb.append(": ");
                escreverJson(sb, e.getValue(), nivel + 1);
                sb.append(++i < mapa.size() ? ",\n" : "\n");
            }
            recuo(sb, nivel);
            sb.append('}');
        } else if (o instanceof Collection) {
            Collection<?> itens = (Collection<?>) o;
            if (itens.isEmpty()) {
                sb.append("[]");
                return;
            }
            sb.append("[\n");
            int i = 0;
            for (Object item : itens) {
                recuo(sb, nivel + 1);
                escreverJson(sb, item, nivel + 1);
                sb.append(++i < itens.size() ? ",\n" : "\n");
            }
            recuo(sb, nivel);
            sb.append(']');
        } else {
            escreverTexto(sb, o.toString());
        }
    }

    private static void recuo(StringBuilder sb, int nivel) {
        for (int i = 0; i < nivel; i++) {
            sb.append("  ");
        }
    }

    private static void escreverTexto(StringBuilder sb, String s) {
        sb.append('"');
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            switch (c) {
                case '"': sb.append("\\\""); break;
                case '\\': sb.append("\\\\"); break;
                case '\n': sb.append("\\n"); break;
                case '\r': sb.append("\\r"); break;
                case '\t': sb.append("\\t"); break;
                default:
                    if (c < 0x20) {
                        sb.append(String.format("\\u%04x", (int) c));
                    } else {
                        sb.append(c);
                    }
            }
        }
        sb.append('"');
    }
}
